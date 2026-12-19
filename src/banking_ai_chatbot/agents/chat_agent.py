import logging

from dotenv import load_dotenv

from langchain_core.messages import HumanMessage
from langchain_core.runnables import RunnableConfig
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver

from ..llm.llm import create_llm
from ..schemas.schema import ChatRequest, ChatState, ChatResponse

from langsmith import traceable


load_dotenv()
logger = logging.getLogger(__name__)

llm = create_llm()


# 1. Node function: reads ChatState, calls LLM, updates state for ChatResponse
@traceable
def chat_node(state: ChatState, config: RunnableConfig) -> dict:
    configurable = config.get("configurable", {})
    metadata = config.get("metadata", {})

    thread_id = configurable.get("thread_id")
    request_id = metadata.get("request_id")

    logger.info("Chat request session_id=%s request_id=%s", thread_id, request_id)

    # Combine prior memory with the new incoming message
    conversation = state.messages + [HumanMessage(content=state.message)]
    ai_msg = llm.invoke(conversation)

    return {
        "messages": [HumanMessage(content=state.message), ai_msg],
        "reply": ai_msg.content,
        "session_id": thread_id,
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
