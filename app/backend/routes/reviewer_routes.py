import json
from fastapi import APIRouter, Header, HTTPException, Body
from typing import Optional, List
from app.backend.utils.csv_loader import load_csv, write_csv
from app.backend.services.assessment_service import AssessmentService
from app.backend.utils.logger import get_logger

router = APIRouter(prefix="/api/reviewer", tags=["reviewer"])
logger = get_logger("reviewer_routes")

CLAIM_FIELDS = [
    "claim_id", "customer_id", "claim_type", "plan_id", 
    "claim_amount", "diagnosis", "hospital_name", "status", "created_at", "documents"
]

@router.get("/claims")
def list_reviewer_claims():
    """Returns a list of all claims for the reviewer dashboard."""
    claims = load_csv("claims.csv")
    for c in claims:
        try:
            c["documents"] = json.loads(c.get("documents", "[]"))
        except Exception:
            c["documents"] = []
    # Return sorted by newest first
    return sorted(claims, key=lambda x: x.get("created_at", ""), reverse=True)

@router.get("/preassess/{claim_id}")
def get_claim_preassessment(
    claim_id: str,
    gemini_api_key: Optional[str] = Header(None, alias="Gemini-API-Key")
):
    """Triggers and returns the AI Pre-Assessment Report for a claim."""
    claims = load_csv("claims.csv")
    claim = None
    for c in claims:
        if c.get("claim_id") == claim_id:
            claim = c
            break
            
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found.")
        
    # Parse documents JSON
    try:
        claim_copy = dict(claim)
        claim_copy["documents"] = json.loads(claim.get("documents", "[]"))
    except Exception:
        claim_copy["documents"] = []
        
    logger.info(f"Running pre-assessment for claim {claim_id} (API Key provided: {bool(gemini_api_key)})")
    
    # Instantiate service and compile report
    service = AssessmentService(api_key=gemini_api_key)
    report = service.run_pre_assessment(claim_copy)
    return report

@router.post("/status")
def update_claim_status(
    claim_id: str = Body(..., embed=True),
    status: str = Body(..., embed=True),
    notes: Optional[str] = Body(None, embed=True)
):
    """Updates the claim status (Approved, Rejected, Escalated, Under Review)."""
    valid_statuses = {"Submitted", "Under Review", "Approved", "Rejected", "Escalated"}
    if status not in valid_statuses:
        raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of {valid_statuses}")
        
    claims = load_csv("claims.csv")
    claim_idx = -1
    for idx, c in enumerate(claims):
        if c.get("claim_id") == claim_id:
            claim_idx = idx
            break
            
    if claim_idx == -1:
        raise HTTPException(status_code=404, detail="Claim not found.")
        
    claims[claim_idx]["status"] = status
    # Append reviewer comments to the claim if desired, or simply record the state change
    write_csv("claims.csv", claims, CLAIM_FIELDS)
    logger.info(f"Claim {claim_id} status updated to {status} by reviewer.")
    return {"message": f"Claim status updated to {status} successfully.", "claim_id": claim_id}
