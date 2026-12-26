
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.assistant_router import assistant_router
from app.api.auth_router import auth_router
from app.api.router import api_router
from app.core.config import settings


is_render = os.getenv("RENDER", "").lower() == "true"

allowed_origins = [
    origin.strip()
    for origin in settings.cors_origins.split(",")
    if origin.strip()
]


app = FastAPI(
    title="WorkForceIQ API",
    description="Backend API for the AI Workforce Intelligence Platform",
    version="0.1.0",
    docs_url=None if is_render else "/docs",
    redoc_url=None if is_render else "/redoc",
    openapi_url=None if is_render else "/openapi.json",
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(
    api_router,
    prefix="/api/v1",
)

app.include_router(
    auth_router,
    prefix="/api/v1",
)

app.include_router(
    assistant_router,
    prefix="/api/v1",
)


@app.get("/")
def root():
    return {
        "application": "WorkForceIQ API",
        "status": "running",
        "version": "0.1.0",
    }
