from fastapi import APIRouter, Depends
from typing import Dict, Any

from app.backend.utils.csv_loader import load_csv
from app.backend.utils.dependencies import get_current_user

router = APIRouter(prefix="/api/portal", tags=["portal"])

@router.get("/plans")
def get_insurance_plans(current_user: Dict[str, Any] = Depends(get_current_user)):
    """Returns the list of available insurance plans."""
    plans = load_csv("insurance_plans.csv")
    return {"plans": plans}

@router.get("/hospitals")
def get_hospitals(current_user: Dict[str, Any] = Depends(get_current_user)):
    """Returns a safe list of hospitals for the Cashless path (no password hashes)."""
    hospitals = load_csv("hospitals.csv")
    safe_hospitals = []
    for h in hospitals:
        safe_hospitals.append({
            "Hospital_ID": h.get("Hospital_ID", ""),
            "Hospital_Name": h.get("Hospital_Name", ""),
            "City": h.get("City", ""),
            "Tier": h.get("Tier", ""),
            "Network_Status": h.get("Network_Status", "")
        })
    return {"hospitals": safe_hospitals}

@router.get("/checklists")
def get_checklists(current_user: Dict[str, Any] = Depends(get_current_user)):
    """Returns both Reimbursement and Cashless checklists."""
    reimbursement = load_csv("reimbursement_checklist.csv")
    cashless = load_csv("cashless_checklist.csv")
    
    return {
        "reimbursement": reimbursement,
        "cashless": cashless
    }
