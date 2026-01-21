import os
from pathlib import Path
from dotenv import load_dotenv
from loguru import logger
from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # General
    active_profile: str = Field(alias="PROFILE_ACTIVE", default="dev")
    
    # API
    scan_dashboard_api: str = Field(alias="SCAN_DASHBOARD_API", default="")
    
    # Models
    openai_api_key: str = Field(alias="OPENAI_API_KEY", default="")
    
    # Model Config (Defaults if not in env)
    model_type: str = "gpt-4"
    model_input_cost: int = 10
    model_output_cost: int = 30
    model_temperature: float = 0.5
    model_top_p: float = 0.9
    
    # Logging
    log_level: str = "DEBUG"
    log_format_general: str = "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"
    log_format_error: str = "{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <8} | {name}:{function}:{line} - {message}"
    
    class Config:
        case_sensitive = False
        env_file = None # Handled manually

@lru_cache()
def get_settings():
    # Manual loading to support dynamic .env selection based on PROFILE_ACTIVE
    # Default to assuming we are in src/scan_assistant
    # So secrets is in ../../secrets
    
    active_profile = os.getenv("PROFILE_ACTIVE", "dev")
    
    # Try different paths to find secrets
    base_dir = Path(__file__).resolve().parent.parent.parent.parent # ....../src/scan_assistant/core/ -> ../../../../
    secrets_dir = base_dir / "secrets"
    
    env_file = secrets_dir / f".env-{active_profile}"
    
    logger.info(f"Loading settings from: {env_file}")
    
    if env_file.exists():
        load_dotenv(env_file)
    else:
        logger.warning(f"Env file not found at {env_file}, relying on system env vars")
        
    return Settings()

cfg = get_settings()
