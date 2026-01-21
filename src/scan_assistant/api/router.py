from fastapi import APIRouter
from src.scan_assistant.api.routes import inference

api_router = APIRouter()
api_router.include_router(inference.router, prefix="/inference", tags=["inference"])
