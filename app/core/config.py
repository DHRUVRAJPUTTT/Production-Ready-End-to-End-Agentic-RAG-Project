from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


# Main project directory
BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):

    # AWS configuration
    aws_region: str = "ap-south-1"
    dynamodb_audit_table: str = "enterprise-copilot-audit"
    # Application settings
    app_name: str = "Enterprise IT Support Agentic RAG Copilot"
    app_env: str = "development"

    # Groq LLM settings
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-20b"

    # Tavily web search settings
    tavily_api_key: str = ""

    # Pinecone vector database settings
    pinecone_api_key: str = ""
    pinecone_index_name: str = "fde-it-support-rag"
    pinecone_namespace: str = "company-it-kb"

    # Hugging Face embedding settings
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"

    # Retrieval and agent settings
    top_k: int = 4
    max_retries: int = 2

    # Application security
    admin_api_key: str = "change-me"

    # Project directories
    audit_db_path: str = str(BASE_DIR / "data" / "audit.db")
    upload_dir: str = str(BASE_DIR / "uploads")
    sample_kb_dir: str = str(BASE_DIR / "data" / "sample_kb")

    # Environment configuration
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        extra="ignore",
        case_sensitive=False,
    )

#lru_cache makes get_settings() create the configuration object once and reuse it,
#rather than repeatedly creating it.
@lru_cache
def get_settings() -> Settings:
    return Settings()

   # lru_cache prevents repeatedly creating a Settings() object by caching and reusing the result of get_settings().

#The first call creates the object. Subsequent calls reuse that same object.


#LRU = Least Recently Used.

#It's a caching strategy that removes the least recently accessed cached item when the cache reaches its limit.

#In your case, @lru_cache caches the result of get_settings().

#Since you're using it without specifying a size, Python uses a default maximum cache size of 128 entries.`