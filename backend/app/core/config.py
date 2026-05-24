from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    PROJECT_NAME: str = "My AI Brother"
    VERSION: str = "1.0.0"
    API_PREFIX: str = "/api"

    SKILLS_DIR: str = os.path.join(os.path.dirname(os.path.dirname(__file__)), "..", "skills")

    OPENAI_API_KEY: Optional[str] = None
    OPENAI_BASE_URL: str = "https://api.deepseek.com"
    DEFAULT_MODEL: str = "deepseek-chat"
    FLASH_MODEL: str = "deepseek-v4-flash"
    PRO_MODEL: str = "deepseek-v4-pro"
    
    # DeepSeek thinking mode configuration
    ENABLE_THINKING_MODE: bool = True
    DEFAULT_REASONING_EFFORT: str = "high"  # Options: high, max
    
    # Weather API configuration
    WEATHER_API_KEY: Optional[str] = None

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
