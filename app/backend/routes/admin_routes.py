import os
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from typing import Dict, Any

from app.backend.utils.dependencies import get_current_user
from app.backend.services.rag_service import RAGService
from app.backend.utils.logger import get_logger

router = APIRouter(prefix="/api/admin", tags=["admin"])
logger = get_logger("admin_routes")

@router.post("/upload_policy")
async def upload_policy(
    file: UploadFile = File(...),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Uploads a Policy PDF and indexes it into the ChromaDB RAG."""
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Only Admins can upload policy documents.")
        
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
        
    # Read file
    file_bytes = await file.read()
    
    # Save to a temporary or permanent policy dir
    policy_dir = os.path.join("data", "policies")
    os.makedirs(policy_dir, exist_ok=True)
    
    file_path = os.path.join(policy_dir, file.filename)
    with open(file_path, "wb") as f:
        f.write(file_bytes)
        
    # Add to RAG
    try:
        rag = RAGService()
        rag.rebuild()
        logger.info(f"Admin {current_user.get('sub')} uploaded policy {file.filename} and rebuilt RAG index.")
        return {"message": f"Successfully indexed {file.filename} into RAG database."}
    except Exception as e:
        logger.error(f"Failed to index policy to RAG: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to process PDF for RAG: {str(e)}")
