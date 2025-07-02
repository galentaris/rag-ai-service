from fastapi import APIRouter, HTTPException
from app.model.schemas import AskRequest
from app.service.chatbot_service import get_chain

router = APIRouter(
    prefix="/chatbot",
    tags=["chatbot"]
)

# Endpoint API untuk bertanya ke RAG
@router.post("/ask")
async def ask_question(request: AskRequest):
    try:        
        # Get chain with project-specific context
        chain = get_chain(request.project_name)
        response = chain.invoke({"question": request.question})
        
        return {
            "question": request.question, 
            "answer": response,
            "project_name": request.project_name
        }
    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))