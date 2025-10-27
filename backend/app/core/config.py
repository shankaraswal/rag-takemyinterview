"""
Application configuration settings
"""

from typing import List
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings"""
    
    # Environment
    DEBUG: bool = Field(default=True, description="Debug mode")
    ENVIRONMENT: str = Field(default="development", description="Environment name")
    
    # Database
    DATABASE_URL: str = Field(
        default="sqlite:///./rag_interview_prep.db",
        description="Database connection URL"
    )
    
    # Security
    SECRET_KEY: str = Field(
        default="your-secret-key-change-in-production",
        description="Secret key for JWT tokens"
    )
    ALGORITHM: str = Field(default="HS256", description="JWT algorithm")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(
        default=30, description="Access token expiration time"
    )
    
    # CORS
    ALLOWED_ORIGINS: List[str] = Field(
        default=["http://localhost:3000", "http://127.0.0.1:3000"],
        description="Allowed CORS origins"
    )
    
    # LLM Configuration
    OPENAI_API_KEY: str = Field(default="", description="OpenAI API key")
    ANTHROPIC_API_KEY: str = Field(default="", description="Anthropic API key")
    
    # Vector Database
    VECTOR_DB_PATH: str = Field(
        default="./data/vector_db", description="Vector database storage path"
    )
    EMBEDDINGS_MODEL: str = Field(
        default="all-MiniLM-L6-v2", description="Sentence transformer model"
    )
    
    # File Storage
    UPLOAD_DIR: str = Field(
        default="./data/uploads", description="File upload directory"
    )
    MAX_FILE_SIZE: int = Field(
        default=10485760, description="Maximum file size in bytes (10MB)"
    )
    
    # Redis (optional)
    REDIS_URL: str = Field(
        default="redis://localhost:6379/0", description="Redis connection URL"
    )
    
    # Server
    PORT: int = Field(default=8000, description="Server port")

    # Logging
    LOG_LEVEL: str = Field(default="INFO", description="Logging level")

    class Config:
        env_file = ".env"
        case_sensitive = True


# Global settings instance
settings = Settings()