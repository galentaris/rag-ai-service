from fastapi import APIRouter, HTTPException
from app.model.schemas import AskRequest
from app.service.chatbot_service import get_chain

router = APIRouter()

# Endpoint API untuk bertanya ke RAG
@router.post("/ask")
async def ask_question(request: AskRequest):
    try:
        chain = get_chain()
        response = chain.invoke({"question": request.question})
        return {"question": request.question, "answer": response}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))