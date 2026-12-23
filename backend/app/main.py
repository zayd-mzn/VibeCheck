"""FastAPI application."""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.core.config import settings

app = FastAPI(title=f"{settings.app_name} API",
              description="Plain-English security reports for apps built with AI")

# Same-origin by default (nginx proxies /api); only needed for a separately hosted frontend.
if settings.origins:
    app.add_middleware(CORSMiddleware, allow_origins=settings.origins,
                       allow_methods=["GET", "POST"], allow_headers=["*"])

app.include_router(router)


@app.get("/health")
def health():
    return {"status": "ok"}
