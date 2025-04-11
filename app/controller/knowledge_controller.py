from typing import List
from fastapi.responses import JSONResponse
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from app.dto.knowledge_dto import KnowledgeResponse
from app.model.knowledge import Knowledge
from app.service.knowledge_service import knowledge_service
from sqlalchemy.orm import Session

from database_postgre import get_db

router = APIRouter(
    prefix="/knowledge",
    tags=["Knowledge"]
)

# Endpoint untuk upload file Markdown dan menyimpannya ke ChromaDB
@router.post("/upload", response_model=dict)
async def add_markdown(
    file: UploadFile = File(...),
    project_id: int = Form(...),
    created_by: str = Form(...),
    db: Session = Depends(get_db)
):
    try:
        if not file.filename.endswith(".md"):
            raise HTTPException(status_code=400, detail="File harus berformat .md")
        
        data = await file.read()

        # Simpan ke database dan ChromaDB
        result = knowledge_service.add_knowledge(
            db, file, project_id, created_by, data
        )

        return {
            "message": "File berhasil diunggah dan diproses", 
            "project_id": project_id,
            "created_by": created_by,
            "collection": result["collection"]
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("", response_model=List[KnowledgeResponse])
async def get_all_knowledge(project_id: int = None, db: Session = Depends(get_db)):
    """
    Get all knowledge entries, optionally filtered by project_id
    """
    try:
        knowledge_entries = knowledge_service.get_all_knowledge(db, project_id)
        return knowledge_entries
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    
@router.get("/collection/{project_id}")
async def get_collection_documents(project_id: int, db: Session = Depends(get_db)):
    """
    Get all documents from a specific collection in ChromaDB
    """
    try:
        results = knowledge_service.get_collection_documents(db, project_id)
        return {
            "message": f"Successfully retrieved documents from project id: {project_id}",
            "count": len(results["documents"]) if results["documents"] else 0,
            "data": results
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    
@router.put("/update/{knowledge_id}", response_model=dict)
async def update_knowledge(
    knowledge_id: int,
    file: UploadFile = File(...),
    updated_by: str = Form(...),
    db: Session = Depends(get_db)
):
    """
    Update existing knowledge with new file
    """
    try:
        if not file.filename.endswith(".md"):
            raise HTTPException(status_code=400, detail="File harus berformat .md")
        
        data = await file.read()
        
        # Update knowledge in database and ChromaDB
        result = knowledge_service.update_knowledge(
            db, knowledge_id, file, updated_by, data
        )
        
        return {
            "message": f"Knowledge with ID {knowledge_id} berhasil diperbarui",
            "knowledge_id": knowledge_id,
            "updated_by": updated_by,
            "collection": result["collection"],
            "chunks_count": result["chunks_count"]
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/{knowledge_id}", response_model=dict)
async def delete_knowledge(
    knowledge_id: int,
    db: Session = Depends(get_db)
):
    """
    Delete knowledge by ID (soft delete in PostgreSQL and remove from ChromaDB)
    """
    try:
        result = knowledge_service.delete_knowledge(db, knowledge_id)
        
        return {
            "message": f"Knowledge with ID {knowledge_id} berhasil dihapus",
            "knowledge_id": knowledge_id,
            "collection": result["collection"]
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    
@router.post("/init-db")
async def initialize_database(db: Session = Depends(get_db)):
    try:
        knowledge_service.initiate_chromadb(db)
        return {"message": "ChromaDB berhasil dibuat"}
    except HTTPException as e:
        return {"error": e.detail}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    