from pydantic import BaseModel

class AskRequest(BaseModel):
    question: str
    project_name: str