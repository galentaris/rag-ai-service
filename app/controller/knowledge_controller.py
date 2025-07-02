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

        print(f"Loading vectorstore and ensuring collection '{collection_name}' exists...")
        vectorstore = knowledge_service.load_vectordb(collection_name)
        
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
            base_dir = "/laravel_storage"
            
            # Buat daftar kemungkinan lokasi file
            possible_paths = [
                os.path.join(base_dir, payload.file_path),
                os.path.join(base_dir, "private", payload.file_path)
            ]
            
            full_path = None
            for path in possible_paths:
                print(f"Attempting to find file at: {path}")
                if os.path.exists(path):
                    full_path = path
                    print(f"SUCCESS: File found at {full_path}")
                    break 
            
            if not full_path:
                print(f"CRITICAL: File could not be found in any of the possible locations for payload path '{payload.file_path}'")
                raise HTTPException(status_code=404, detail="File not found on shared volume.")

            try:
                with open(full_path, 'r', encoding='utf-8') as f:
                    document_content = f.read()
                print("Successfully read file from shared volume.")
            except Exception as read_e:
                print(f"ERROR: Found file at {full_path} but failed to read it. Error: {read_e}")
                raise HTTPException(status_code=500, detail=f"File found but could not be read. Error: {read_e}")
        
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