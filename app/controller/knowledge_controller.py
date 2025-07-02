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
        collection_name = payload.project_name.lower().replace(" ", "_")
        
        print(f"Deleting old chunks for knowledge ID {payload.knowledge_id} if they exist.")
        knowledge_service.qdrant_client.delete(
            collection_name=collection_name,
            points_selector=models.FilterSelector(
                filter=models.Filter(
                    must=[
                        models.FieldCondition(
                            key="metadata.knowledge_id",
                            match=models.MatchValue(value=payload.knowledge_id)
                        )
                    ]
                )
            )
        )
        print("Old chunks deleted (if any).")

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

        # Logika chunking dan penambahan metadata (tetap sama)
        chunks = knowledge_service.parse_markdown(document_content)
        for chunk in chunks:
            chunk.metadata["knowledge_id"] = payload.knowledge_id
            chunk.metadata["project_id"] = payload.project_id
            chunk.metadata["type"] = payload.type
            chunk.metadata["title"] = payload.title
        
        # Logika penambahan dokumen (tetap sama, Langchain akan menanganinya)
        vectorstore = knowledge_service.load_vectordb(collection_name)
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
        
        # --- PERUBAHAN LOGIKA DELETE UNTUK QDRANT ---
        # Kita tidak perlu .get() dulu. Langsung panggil delete dengan filter.
        # Kita menggunakan client Qdrant secara langsung karena lebih efisien.
        knowledge_service.qdrant_client.delete(
            collection_name=collection_name,
            points_selector=models.FilterSelector(
                filter=models.Filter(
                    must=[
                        models.FieldCondition(
                            # Perhatikan prefix 'metadata.' yang penting
                            key="metadata.knowledge_id", 
                            match=models.MatchValue(value=payload.knowledge_id)
                        )
                    ]
                )
            )
        )
        # --- AKHIR PERUBAHAN ---
        
        print(f"Delete command executed for knowledge ID {payload.knowledge_id}.")
        return {"status": "success", "message": "Knowledge chunks successfully deleted."}

    except Exception as e:
        print(f"Error deleting knowledge: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error deleting knowledge: {str(e)}")