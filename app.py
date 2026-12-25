import os
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

app = FastAPI(
    title="Nano AI",
    version="0.1.0",
    description="Persian-first Rubika AI bot",
)


@app.get("/")
async def root():
    return {"name": "Nano AI", "status": "scaffold"}


@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "nano-ai"}


@app.post("/api/rubika/webhook")
async def rubika_webhook(request: Request):
    # The Rubika adapter is intentionally disabled until the official
    # webhook payload and authentication contract have been verified.
    if not os.getenv("RUBIKA_TOKEN"):
        return JSONResponse(
            status_code=503,
            content={"status": "not_configured", "detail": "Rubika integration is not configured"},
        )

    return JSONResponse(
        status_code=501,
        content={"status": "not_implemented", "detail": "Rubika webhook adapter is not implemented yet"},
    )
