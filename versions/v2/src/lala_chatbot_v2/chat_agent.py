import logging
from typing import Any

from dotenv import load_dotenv

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.runnables import RunnableConfig
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver

from ..llm.llm import create_llm
from ..schemas.schema import Citation, ChatRequest, ChatState, ChatResponse

from langsmith import traceable
from ..customer_data.tools import RETAIL_BANKING_TOOLS


load_dotenv()
logger = logging.getLogger(__name__)

llm = create_llm()

rag_pipeline = None


def get_rag_pipeline() -> Any:
    """Create the retrieval pipeline lazily so chat startup remains lightweight."""

    global rag_pipeline

    if rag_pipeline is None:
        from ..rag.ingestion.pipeline import RAGPipeline

        rag_pipeline = RAGPipeline()

    return rag_pipeline


def retrieve_context(query: str) -> tuple[list[Any], str]:
    """Retrieve grounded banking context for a chat question."""

    return get_rag_pipeline().build_context(query)


def build_rag_system_message(context: str) -> SystemMessage:
    """Create the grounding instructions used during LLM inference."""

    if context:
        instruction = (
            "You are a banking assistant. Use the retrieved knowledge below to "
            "answer the user's question accurately. Cite the relevant source "
            "names in your answer when possible. Do not add policy details that "
            "are not supported by the retrieved context. If the context is "
            "insufficient, say so and ask for the missing detail.\n\n"
            f"Retrieved knowledge:\n{context}"
        )
    else:
        instruction = (
            "You are a banking assistant. No relevant knowledge was retrieved "
            "for this question. Do not invent bank policies, fees, rates, or "
            "eligibility rules. Ask the user for the missing detail or clearly "
            "state that you cannot verify the answer from the available knowledge."
        )

    return SystemMessage(content=instruction)


tool_by_name = {tool.name: tool for tool in RETAIL_BANKING_TOOLS}


def invoke_retail_tools(
    llm: Any,
    conversation: list[Any],
) -> tuple[Any, list[str]]:
    """Bind and execute retail-data tools when the model requests them."""
    bind_tools = getattr(llm, "bind_tools", None)
    model = bind_tools(RETAIL_BANKING_TOOLS) if bind_tools else llm
    ai_message = model.invoke(conversation)
    used_tools: list[str] = []

    for _ in range(3):
        tool_calls = getattr(ai_message, "tool_calls", None) or []
        if not tool_calls:
            break

        conversation.append(ai_message)
        for tool_call in tool_calls:
            tool_name = tool_call["name"]
            tool = tool_by_name.get(tool_name)
            used_tools.append(tool_name)
            if tool is None:
                output = f"Unknown tool: {tool_name}"
            else:
                output = tool.invoke(tool_call.get("args") or {})

            conversation.append(
                ToolMessage(
                    content=str(output),
                    tool_call_id=tool_call["id"],
                    name=tool_name,
                )
            )

        ai_message = model.invoke(conversation)

    return ai_message, used_tools


# 1. Node function: reads ChatState, calls LLM, updates state for ChatResponse
@traceable
def chat_node(state: ChatState, config: RunnableConfig) -> dict:
    configurable = config.get("configurable", {})
    metadata = config.get("metadata", {})

    thread_id = configurable.get("thread_id")
    request_id = metadata.get("request_id")

    logger.info("Chat request session_id=%s request_id=%s", thread_id, request_id)

    results, context = retrieve_context(state.message)

    grounding_message = build_rag_system_message(context)
    retail_instruction = SystemMessage(
        content=(
            "You can use the retail banking data tools for synthetic customer profiles, "
            "accounts, balances, recent transactions, and transaction codes. "
            "Use tools for specific customer/account facts instead of guessing. "
            "Clearly distinguish synthetic dataset records from verified bank knowledge."
        )
    )
    conversation = (
        [grounding_message, retail_instruction]
        + list(state.messages)
        + [HumanMessage(content=state.message)]
    )
    ai_msg, used_tools = invoke_retail_tools(llm, conversation)
    citations = [
        Citation(
            source=result.payload.get("source_path", "unknown"),
            section=result.payload.get("heading_path") or None,
            score=getattr(result, "score", None),
        )
        for result in results
        if result.payload and result.payload.get("content")
    ]

    return {
        "messages": [HumanMessage(content=state.message), ai_msg],
        "reply": ai_msg.content,
        "session_id": thread_id,
        "citations": citations,
    }


# 2. Build Graph with explicit Input, Internal, and Output schemas
builder = StateGraph(
    state_schema=ChatState,
    input_schema=ChatRequest,
    output_schema=ChatResponse,
)

builder.add_node("chat_node", chat_node)
builder.add_edge(START, "chat_node")
builder.add_edge("chat_node", END)

# 3. Compile Agent with In-Memory Checkpointer
memory = InMemorySaver()

agent = builder.compile(checkpointer=memory)


# # 4. Run Interactive Chat Loop
# if __name__ == "__main__":
#     active_session = uuid4()
#     print(f"New Session Started: {active_session}\n")

#     while True:
#         user_text = input("You: ")
#         if user_text.lower() in ["exit", "quit"]:
#             break

#         req_id = uuid4()

#         # Pass a validated ChatRequest model into the agent
#         request_payload = ChatRequest(
#             message=user_text,
#             session_id=active_session,
#         )

#         config = {
#             "configurable": {"thread_id": str(active_session)},
#             "metadata": {"request_id": str(req_id)},
#         }

#         # Returns a dict matching ChatResponse fields
#         raw_output = agent.invoke(request_payload, config=config)
#         response = ChatResponse(**raw_output, request_id=req_id)

#         print(f"AI: {response.reply}")
#         print(f"(Request UUID: {response.request_id})\n")
