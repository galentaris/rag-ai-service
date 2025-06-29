from typing import List
from fastapi.responses import JSONResponse
from fastapi import APIRouter,HTTPException
from app.model.KnowledgePayload import KnowledgePayload
from app.model.DeletePayload import DeletePayload
from app.service.knowledge_service import knowledge_service
import os

router = APIRouter(
    prefix="/api/knowledge",
    tags=["Knowledge"]
)

@router.post("/v1/process-knowledge")
async def process_knowledge_endpoint(payload: KnowledgePayload):
    print(f"Received job for knowledge ID: {payload.knowledge_id}, Title: {payload.title}")
    
    try:
        collection_name = payload.project_name.lower().replace(" ", "_")
        vectorstore = knowledge_service.load_vectordb(collection_name)

        existing_chunks = vectorstore.get(
            where={"knowledge_id": payload.knowledge_id}
        )

        if existing_chunks and existing_chunks['ids']:
            print(f"Found {len(existing_chunks['ids'])} old chunks for knowledge ID {payload.knowledge_id}. Deleting them first.")
            vectorstore.delete(ids=existing_chunks['ids'])
            print("Old chunks deleted.")

        document_content = ""
        if payload.file_path:
            full_path = os.path.join("/storage", payload.file_path)
            try:
                with open(full_path, 'r', encoding='utf-8') as f:
                    document_content = f.read()
                print(f"Successfully read file from: {full_path}")
            except FileNotFoundError:
                print(f"ERROR: File not found at {full_path}")
                raise HTTPException(status_code=404, detail="File not found on shared volume.")
        elif payload.content:
            document_content = payload.content
        else:
            raise HTTPException(status_code=400, detail="No content or file path provided.")

        chunks = knowledge_service.parse_markdown(document_content)
        for chunk in chunks:
            chunk.metadata["knowledge_id"] = payload.knowledge_id
            chunk.metadata["project_id"] = payload.project_id
            chunk.metadata["type"] = payload.type
            chunk.metadata["title"] = payload.title
        
        vectorstore.add_documents(documents=chunks)
        
        print(f"Processing complete. Added {len(chunks)} new chunks for knowledge ID: {payload.knowledge_id}.")

    except Exception as e:
        print(f"Error processing knowledge: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error processing knowledge: {str(e)}")

    return {
        "status": "success", 
        "message": "Knowledge processed/updated and indexed.",
        "chunks_added": len(chunks)
    }

@router.post("/v1/delete-knowledge")
async def delete_knowledge_endpoint(payload: DeletePayload):
    print(f"Received delete request for knowledge ID: {payload.knowledge_id}")

    try:
        collection_name = payload.project_name.lower().replace(" ", "_")
        vectorstore = knowledge_service.load_vectordb(collection_name)

        existing_chunks = vectorstore.get(
            where={"knowledge_id": payload.knowledge_id}
        )

        if not existing_chunks or not existing_chunks['ids']:
            print(f"No chunks found for knowledge ID {payload.knowledge_id}. Nothing to delete.")
            return {"status": "success", "message": "No documents found to delete."}

        vectorstore.delete(ids=existing_chunks['ids'])
        print(f"Successfully deleted {len(existing_chunks['ids'])} chunks for knowledge ID {payload.knowledge_id}.")

        return {"status": "success", "message": "Knowledge chunks successfully deleted."}

    except Exception as e:
        print(f"Error deleting knowledge: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error deleting knowledge: {str(e)}")