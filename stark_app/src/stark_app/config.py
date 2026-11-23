from dataclasses import dataclass, field
from pathlib import Path
import os
from dotenv import load_dotenv
load_dotenv(Path.cwd()/'.env', override=True)
@dataclass(frozen=True)
class Config:
    neo4j_uri: str = field(default_factory=lambda:os.getenv('NEO4J_URI','bolt://127.0.0.1:7687'))
    neo4j_username: str = field(default_factory=lambda:os.getenv('NEO4J_USERNAME','neo4j'))
    neo4j_password: str = field(default_factory=lambda:os.getenv('NEO4J_PASSWORD',''))
    neo4j_database: str = field(default_factory=lambda:os.getenv('NEO4J_DATABASE','neo4j'))
    ollama_url: str = field(default_factory=lambda:os.getenv('OLLAMA_BASE_URL','http://127.0.0.1:11434'))
    ollama_model: str = field(default_factory=lambda:os.getenv('OLLAMA_MODEL','gemma3n:e4b'))
    gemini_key: str = field(default_factory=lambda:os.getenv('GEMINI_API_KEY',''))
    gemini_model: str = field(default_factory=lambda:os.getenv('GEMINI_MODEL','gemini-2.5-flash'))
    provider: str = field(default_factory=lambda:os.getenv('STARK_LLM_PROVIDER','gemini'))
    answer_mode: str = field(default_factory=lambda:os.getenv('STARK_ANSWER_MODE','hybrid'))
    data_dir: Path = field(default_factory=lambda:Path(os.getenv('STARK_DATA_DIR','./stark_data')).resolve())
    max_context_chars: int = field(default_factory=lambda:int(os.getenv('STARK_MAX_CONTEXT_CHARS','22000')))
