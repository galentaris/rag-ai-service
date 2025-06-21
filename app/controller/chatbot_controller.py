from fastapi import APIRouter, Depends, HTTPException
from app.model.schemas import AskRequest
from sqlalchemy.orm import Session
from app.service.chatbot_service import get_chain
from app.service.project_service import project_service
from database_postgre import get_db

router = APIRouter(
    prefix="/chatbot",
    tags=["chatbot"]
)

# Endpoint API untuk bertanya ke RAG
@router.post("/ask")
async def ask_question(request: AskRequest, db: Session = Depends(get_db)):
    try:
        # Validate that the project exists
        project = project_service.get_project_by_id(db, request.project_id)
        
        # Get chain with project-specific context
        chain = get_chain(db, request.project_id)
        response = chain.invoke({"question": request.question})
        
        return {
            "question": request.question, 
            "answer": response,
            "project_id": request.project_id,
            "project_name": project.name
        }
    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))