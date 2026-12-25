from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.config import Settings

app = FastAPI(
    title="Nano AI",
    version="0.2.0",
    description="Persian-first Rubika AI bot",
)


@app.get("/")
async def root():
    return {
        "name": "Nano AI",
        "status": "scaffold",
        "runtime": "vercel-python",
    }


@app.get("/api/health")
async def health():
    settings = Settings.from_env()
    return {
        "status": "ok",
        "service": "nano-ai",
        "services": {
            "supabase_configured": settings.supabase_configured,
            "openrouter_configured": settings.openrouter_configured,
        },
    }


@app.get("/api/health/ready")
async def readiness():
    settings = Settings.from_env()
    missing = []
    if not settings.supabase_configured:
        missing.append("supabase")
    if not settings.openrouter_configured:
        missing.append("openrouter")

    if missing:
        return JSONResponse(
            status_code=503,
            content={"status": "not_ready", "missing_configuration": missing},
        )

    return {"status": "ready", "service": "nano-ai"}


@app.post("/api/rubika/webhook")
async def rubika_webhook(request: Request):
    # This route remains closed until the official Rubika webhook contract
    # and request-authentication mechanism have been verified and implemented.
    return JSONResponse(
        status_code=501,
        content={
            "status": "not_implemented",
            "detail": "Rubika webhook adapter is not implemented yet",
        },
    )
