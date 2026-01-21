from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from src.scan_assistant.api.router import api_router
from src.scan_assistant.core.config import cfg

def create_application() -> FastAPI:
    application = FastAPI(
        title="Inference Scan Assistant",
        version="1.0.0",
        docs_url="/docs",
        openapi_url="/openapi.json",
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(api_router, prefix="/api/v1")

    logger.info("Application initialized")
    return application

app = create_application()
