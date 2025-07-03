from pydantic import BaseModel

class CreateCollectionPayload(BaseModel):
    project_id: int

class DeleteCollectionPayload(BaseModel):
    project_id: int
