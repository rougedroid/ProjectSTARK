from dataclasses import dataclass
from pathlib import Path
import os
@dataclass(frozen=True)
class Config:
    neo4j_uri: str = os.getenv('NEO4J_URI','bolt://127.0.0.1:7687')
    neo4j_username: str = os.getenv('NEO4J_USERNAME','neo4j')
    neo4j_password: str = os.getenv('NEO4J_PASSWORD','')
    neo4j_database: str = os.getenv('NEO4J_DATABASE','neo4j')
    ollama_url: str = os.getenv('OLLAMA_BASE_URL','http://127.0.0.1:11434')
    ollama_model: str = os.getenv('OLLAMA_MODEL','gemma3n:e4b')
    gemini_key: str = os.getenv('GEMINI_API_KEY','')
    gemini_model: str = os.getenv('GEMINI_MODEL','gemini-2.5-flash')
    provider: str = os.getenv('STARK_LLM_PROVIDER','gemini')
    answer_mode: str = os.getenv('STARK_ANSWER_MODE','hybrid')
    data_dir: Path = Path(os.getenv('STARK_DATA_DIR','./stark_data')).resolve()
    max_context_chars: int = int(os.getenv('STARK_MAX_CONTEXT_CHARS','22000'))
