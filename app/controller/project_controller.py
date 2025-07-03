from fastapi import APIRouter, HTTPException
from app.model.ProjectPayload import CreateCollectionPayload, DeleteCollectionPayload
from app.service.project_service import project_service

router = APIRouter(
    prefix="/api/project",
    tags=["Project Management"]
)

@router.post("/v1/create-collection")
async def create_collection_endpoint(payload: CreateCollectionPayload):
    try:
        project_service.create_collection(payload.project_id)
        return {"status": "success", "message": f"Collection for project '{payload.project_id}' ensured to exist."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/v1/delete-collection")
async def delete_collection_endpoint(payload: DeleteCollectionPayload):
    try:
        project_service.delete_collection(payload.project_id)
        return {"status": "success", "message": f"Collection for project '{payload.project_id}' deleted."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
