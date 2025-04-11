from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

class KnowledgeCreate(BaseModel):
    title: str
    text: str
    file_path: str
    project_id: int
    type: str
    created_by: str

class KnowledgeResponse(BaseModel):
    id: int
    title: str
    text: str
    file_path: str
    project_id: int
    type: str
    created_by: str
    created_at: str
    updated_at: str
    deleted: bool

    class Config:
        from_attributes = True

class FileUploadRequest(BaseModel):
    project_id: int
    created_by: str