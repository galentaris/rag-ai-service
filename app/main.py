from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.controller.knowledge_controller import router as knowledge_router
from app.controller.chatbot_controller import router as chatbot_router
from app.controller.project_controller import router as project_router
import uvicorn

app = FastAPI()

origins = [
    "http://localhost:5173",
    "http://localhost:8000"
    "http://localhost",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(knowledge_router)
app.include_router(chatbot_router)
app.include_router(project_router)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=9000)