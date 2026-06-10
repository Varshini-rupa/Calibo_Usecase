import json
import datetime
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends
from pydantic import BaseModel
from typing import Dict, Any
from typing import List, Optional
from app.backend.utils.csv_loader import load_csv, write_csv, append_csv
from app.backend.services.document_service import save_uploaded_file, classify_and_extract
from app.backend.utils.logger import get_logger
from app.backend.utils.dependencies import get_current_user

router = APIRouter(prefix="/api/claims", tags=["claims"])
logger = get_logger("claim_routes")

CLAIM_FIELDS = [
    "claim_id", "customer_id", "claim_type", "plan_id", 
    "claim_amount", "diagnosis", "hospital_name", "status", "created_at", "documents"
]

@router.get("/plans")
def get_plans():
    """Returns all HDFC ERGO insurance plans."""
    return load_csv("insurance_plans.csv")

@router.get("/checklists")
def get_checklists(claim_type: str):
    """Returns document checklist for cashless or reimbursement pathways."""
    filename = "cashless_checklist.csv" if claim_type.lower() == "cashless" else "reimbursement_checklist.csv"
    return load_csv(filename)

@router.post("/submit")
def submit_claim(
    customer_id: str = Form(...),
    claim_type: str = Form(...),
    plan_id: str = Form(...),
    claim_amount: float = Form(...),
    diagnosis: str = Form(...),
    hospital_name: str = Form(...)
):
    """Submits the initial claim shell details."""
    claim_id = f"CLM-{int(datetime.datetime.now().timestamp() * 1000)}"
    created_at = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    new_claim = {
        "claim_id": claim_id,
        "customer_id": customer_id,
        "claim_type": claim_type,
        "plan_id": plan_id,
        "claim_amount": claim_amount,
        "diagnosis": diagnosis,
        "hospital_name": hospital_name,
        "status": "Submitted",
        "created_at": created_at,
        "documents": "[]"
    }
    
    append_csv("claims.csv", new_claim, CLAIM_FIELDS)
    logger.info(f"New claim {claim_id} submitted by {customer_id}")
    return new_claim

@router.post("/upload")
async def upload_document(
    claim_id: str = Form(...),
    document_type: str = Form(...),
    file: UploadFile = File(...)
):
    """Uploads a document for a claim, extracts text, classifies type, and saves to registry."""
    # 1. Read files and verify claim exists
    claims = load_csv("claims.csv")
    claim_idx = -1
    for idx, c in enumerate(claims):
        if c.get("claim_id") == claim_id:
            claim_idx = idx
            break
            
    if claim_idx == -1:
        raise HTTPException(status_code=404, detail="Claim record not found.")
        
    claim = claims[claim_idx]
    
    # 2. Save document locally
    file_bytes = await file.read()
    filename = f"{claim_id}_{document_type}_{file.filename}"
    
    try:
        saved_path = save_uploaded_file(file_bytes, filename)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
        
    # 3. OCR text extraction & document classification
    meta = classify_and_extract(filename, saved_path)
    
    # Ensure it updates or sets the target document type override
    doc_info = {
        "filename": filename,
        "file_size": len(file_bytes),
        "content_type": file.content_type,
        "extracted_text": meta.get("extracted_text", ""),
        "classified_type": document_type # use the form input document type explicitly
    }
    
    # 4. Update claim document array
    try:
        uploaded_docs = json.loads(claim.get("documents", "[]"))
    except Exception:
        uploaded_docs = []
        
    # Remove existing document of the same type if uploaded again to prevent duplicates
    uploaded_docs = [d for d in uploaded_docs if d.get("classified_type") != document_type]
    uploaded_docs.append(doc_info)
    
    claim["documents"] = json.dumps(uploaded_docs)
    
    # Write back claims
    write_csv("claims.csv", claims, CLAIM_FIELDS)
    logger.info(f"Document {filename} uploaded for claim {claim_id}")
    
    return {
        "message": "File uploaded and processed successfully.",
        "doc_info": {
            "filename": doc_info["filename"],
            "classified_type": doc_info["classified_type"],
            "text_length": len(doc_info["extracted_text"] or "")
        }
    }

@router.get("/customer/{customer_id}")
def get_customer_claims(customer_id: str):
    """Retrieves all claims submitted by a specific customer."""
    claims = load_csv("claims.csv")
    filtered = []
    for c in claims:
        if c.get("customer_id") == customer_id:
            # Parse documents JSON
            try:
                c["documents"] = json.loads(c.get("documents", "[]"))
            except Exception:
                c["documents"] = []
            filtered.append(c)
    return filtered

@router.get("/{claim_id}")
def get_claim_details(claim_id: str):
    """Retrieves detailed record for a claim."""
    claims = load_csv("claims.csv")
    for c in claims:
        if c.get("claim_id") == claim_id:
            try:
                c["documents"] = json.loads(c.get("documents", "[]"))
            except Exception:
                c["documents"] = []
            return c
    raise HTTPException(status_code=404, detail="Claim not found.")

class StatusUpdateRequest(BaseModel):
    status: str

@router.patch("/{claim_id}/status")
def update_claim_status(
    claim_id: str, 
    request: StatusUpdateRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Updates the status of a claim (e.g. Approved, Rejected, Escalated)."""
    if current_user.get("role") not in ["reviewer", "admin"]:
        raise HTTPException(status_code=403, detail="Not authorized to update claim status.")
        
    claims = load_csv("claims.csv")
    for c in claims:
        if c.get("claim_id") == claim_id:
            c["status"] = request.status
            write_csv("claims.csv", claims, CLAIM_FIELDS)
            logger.info(f"Claim {claim_id} status updated to {request.status} by {current_user.get('sub')}")
            return {"message": "Status updated successfully.", "status": request.status}
            
    raise HTTPException(status_code=404, detail="Claim not found.")
