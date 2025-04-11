from pydantic import BaseModel
from typing import List, Optional


class ProjectCreate(BaseModel):
    name: str


class ProjectResponse(BaseModel):
    id: int
    name: str
    created_at: str
    updated_at: str
    deleted: bool

    class Config:
        from_attributes = True