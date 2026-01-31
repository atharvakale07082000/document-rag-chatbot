"""
Document Chatbot Configuration
Loads settings from environment variables.
"""
from pydantic_settings import BaseSettings
from pydantic import Field
from typing import List
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Gemini API
    gemini_api_key: str = Field(..., env="GEMINI_API_KEY")
    gemini_model: str = Field("gemini-1.5-flash", env="GEMINI_MODEL")
    
    # MongoDB
    mongodb_uri: str = Field("mongodb://localhost:27017", env="MONGODB_URI")
    mongodb_db_name: str = Field("document_chatbot", env="MONGODB_DB_NAME")
    
    # ChromaDB
    chroma_persist_dir: str = Field("./chroma_data", env="CHROMA_PERSIST_DIR")
    
    # File Storage
    storage_dir: str = Field("./storage", env="STORAGE_DIR")
    
    # Server
    host: str = Field("0.0.0.0", env="HOST")
    port: int = Field(8000, env="PORT")
    debug: bool = Field(False, env="DEBUG")
    
    # Rate Limiting
    rate_limit_requests: int = Field(10, env="RATE_LIMIT_REQUESTS")
    rate_limit_window: int = Field(60, env="RATE_LIMIT_WINDOW")
    
    # File Upload
    max_file_size_mb: int = Field(50, env="MAX_FILE_SIZE_MB")
    allowed_extensions: str = Field(
        "pdf,docx,pptx,xlsx,csv,txt,md",
        env="ALLOWED_EXTENSIONS"
    )
    
    # Embedding
    embedding_model: str = Field("text-embedding-004", env="EMBEDDING_MODEL")
    embedding_dimension: int = Field(768, env="EMBEDDING_DIMENSION")
    # Chat
    top_k_chunks: int = Field(5, env="TOP_K_CHUNKS")
    max_context_tokens: int = Field(8000, env="MAX_CONTEXT_TOKENS")

    # Auth
    secret_key: str = Field("your-secret-key-please-change", env="SECRET_KEY")
    algorithm: str = Field("HS256", env="ALGORITHM")
    access_token_expire_minutes: int = Field(30, env="ACCESS_TOKEN_EXPIRE_MINUTES")
    
    @property
    def allowed_extensions_list(self) -> List[str]:
        """Parse allowed extensions into a list."""
        return [ext.strip().lower() for ext in self.allowed_extensions.split(",")]
    
    @property
    def max_file_size_bytes(self) -> int:
        """Convert MB to bytes."""
        return self.max_file_size_mb * 1024 * 1024
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
