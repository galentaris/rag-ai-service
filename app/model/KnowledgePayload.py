from pydantic import BaseModel
from typing import Optional

class KnowledgePayload(BaseModel):
    knowledge_id: int
    title: str
    file_path: Optional[str] = None
    content: Optional[str] = None
    project_id: int
    project_name: str
    type: str