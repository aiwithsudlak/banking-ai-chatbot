from fastapi import FastAPI, HTTPException

app = FastAPI(title="Lala Bank V2 Placeholder")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "version": "v2"}


@app.post("/chat")
async def chat(payload: dict) -> dict:
    raise HTTPException(
        status_code=503,
        detail="V2 is reserved for the Groq prompt-engineering implementation.",
    )
