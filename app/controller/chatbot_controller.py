from fastapi import APIRouter, HTTPException
from app.model.schemas import AskRequest
from app.service.chatbot_service import get_chain
from langchain_community.callbacks import get_openai_callback


router = APIRouter(
    prefix="/api/chatbot",
    tags=["chatbot"]
)

@router.post("/ask")
async def ask_question(request: AskRequest):
    try:        
        chain = get_chain(request.project_id)
        
        with get_openai_callback() as cb:
            response_text = chain.invoke({"question": request.question})
            
            token_info = {
                "total_tokens": cb.total_tokens,
                "prompt_tokens": cb.prompt_tokens,
                "completion_tokens": cb.completion_tokens,
                "total_cost_usd": cb.total_cost,
            }

        return {
            "question": request.question, 
            "answer": response_text,
            "project_id": request.project_id,
            "token_usage": token_info
        }
    except HTTPException as e:
        raise e
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        raise HTTPException(status_code=500, detail=str(e))