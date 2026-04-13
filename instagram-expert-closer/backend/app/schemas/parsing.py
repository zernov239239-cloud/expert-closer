from pydantic import BaseModel
from typing import Optional, List

class StartParsingRequest(BaseModel):
    niche_id: int
    source_type: str
    source_value: str
    max_experts: int = 100

class ParsingTaskResponse(BaseModel):
    task_id: str
    status: str
    niche_id: int
    source_value: str

class AddNicheRequest(BaseModel):
    name: str
    keywords: List[str]
    description: Optional[str] = None
    priority: int = 1

class AddParseSourceRequest(BaseModel):
    niche_id: int
    source_type: str
    source_value: str
    priority: int = 1