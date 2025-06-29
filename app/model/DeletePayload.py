from pydantic import BaseModel

class DeletePayload(BaseModel):
    knowledge_id: int
    project_name: str