from pydantic import BaseModel,Field
from typing import Any,Literal
class Message(BaseModel):
    role: Literal['user','assistant']
    content: str = Field(max_length=12000)
class Query(BaseModel):
    question: str = Field(min_length=1,max_length=5000)
    document_id: str|None = None
    provider: Literal['gemini','ollama']|None = None
    mode: Literal['hybrid','symbolic']|None = None
    previous_operators: list[dict[str,Any]] = Field(default_factory=list,max_length=500)
    history: list[Message] = Field(default_factory=list,max_length=30)
class Answer(BaseModel):
    answer: str
    status: Literal['symbolically_verified','llm_interpreted','unresolved']
    citations: list[dict[str,Any]] = Field(default_factory=list)
    reasoning_steps: list[dict[str,Any]] = Field(default_factory=list)
    structured: dict[str,Any] = Field(default_factory=dict)
    diagnostics: list[str] = Field(default_factory=list)
    provider: str
    mode: str
