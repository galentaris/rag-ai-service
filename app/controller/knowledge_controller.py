from langchain_openai import OpenAIEmbeddings
from fastapi import APIRouter, HTTPException, UploadFile
from langchain_community.vectorstores import Chroma
from app.service.knowledge_service import chunk_markdown, COLLECTION_NAME, CHROMA_PATH

router = APIRouter()

# Endpoint untuk upload file Markdown dan menyimpannya ke ChromaDB
@router.post("/add-knowledge")
async def add_markdown(file: UploadFile):
    if not file.filename.endswith(".md"):
        raise HTTPException(status_code=400, detail="File harus berformat .md")
    
    data = await file.read()
    data = data.decode("utf-8")

    chunks = chunk_markdown(data)

    # Simpan ke ChromaDB
    vectorstore = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=OpenAIEmbeddings(),
        persist_directory=CHROMA_PATH
    )
    vectorstore.add_documents(documents=chunks)

    return {
        "message": "File berhasil diunggah dan diproses", 
        "filename": file.filename, 
        "chunks_added": len(chunks)
    }