from fastapi import FastAPI, HTTPException

app = FastAPI(title="Lala Bank V3 Placeholder")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "version": "v3"}


@app.post("/chat")
async def chat(payload: dict) -> dict:
    raise HTTPException(
        status_code=503,
        detail="V3 is reserved for the agent and tools implementation.",
    )
