from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import ask, recalls

app = FastAPI(
    title="SafeFinds AI",
    description="AI product-safety advisor over CPSC recalls",
    version="0.3.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins.split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(ask.router)
app.include_router(recalls.router)


@app.get("/health", tags=["system"])
def health():
    return {"status": "ok", "app": "SafeFinds AI", "llm_model": settings.llm_model}
