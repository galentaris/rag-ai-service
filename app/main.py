from fastapi import FastAPI
from app.controller.knowledge_controller import router as knowledge_router
from app.controller.chatbot_controller import router as chatbot_router
from app.controller.project_controller import router as project_router
import uvicorn
from database_postgre import Base, engine

app = FastAPI()
Base.metadata.create_all(bind=engine)

app.include_router(knowledge_router)
app.include_router(chatbot_router)
app.include_router(project_router)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=9000)