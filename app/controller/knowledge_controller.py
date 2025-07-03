from typing import List
from fastapi.responses import JSONResponse
from fastapi import APIRouter,HTTPException
from app.model.KnowledgePayload import KnowledgePayload
from app.model.DeletePayload import DeletePayload
from app.service.knowledge_service import knowledge_service
import os
from qdrant_client import models

router = APIRouter(
    prefix="/api/knowledge",
    tags=["Knowledge"]
)

@router.post("/v1/process-knowledge")
async def process_knowledge_endpoint(payload: KnowledgePayload):
    print(f"Received job for knowledge ID: {payload.knowledge_id}, Title: {payload.title}")
    
    try:
        # Get document content from file path or direct content
        document_content = knowledge_service.read_document_content(
            file_path=payload.file_path,
            content=payload.content
        )
        
        # Process knowledge and add to vector database
        chunks = knowledge_service.process_knowledge(
            knowledge_id=payload.knowledge_id,
            title=payload.title,
            content=document_content,
            project_id=payload.project_id,
            type_name=payload.type
        )
        
        print(f"Processing complete. Added {len(chunks)} new chunks for knowledge ID: {payload.knowledge_id}.")
        
        # Handle general knowledge type distribution
        additional_collections = 0
        if payload.type == "general":
            print(f"Knowledge type is 'general'. Adding to all other collections...")
            collection_name = payload.project_id
            additional_collections = knowledge_service.distribute_general_knowledge(
                chunks=chunks, 
                knowledge_id=payload.knowledge_id,
                original_collection=collection_name
            )
            print(f"General knowledge added to {additional_collections} additional collections.")

    except Exception as e:
        print(f"Error processing knowledge: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error processing knowledge: {str(e)}")

    return {
        "status": "success", 
        "message": "Knowledge processed/updated and indexed.",
        "chunks_added": len(chunks),
        "additional_collections": additional_collections if payload.type == "general" else 0
    }

@router.post("/v1/delete-knowledge")
async def delete_knowledge_endpoint(payload: DeletePayload):
    print(f"Received delete request for knowledge ID: {payload.knowledge_id}")

    try:
        collection_name = payload.project_id
        
        knowledge_service.delete_knowledge_chunks(
            collection_name=collection_name,
            knowledge_id=payload.knowledge_id
        )
        
        print(f"Delete command executed for knowledge ID {payload.knowledge_id}.")
        return {"status": "success", "message": "Knowledge chunks successfully deleted."}

    except Exception as e:
        print(f"Error deleting knowledge: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error deleting knowledge: {str(e)}")