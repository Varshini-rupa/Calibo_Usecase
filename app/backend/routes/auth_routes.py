from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Dict, Any

from app.backend.utils.csv_loader import load_csv
from app.backend.utils.auth_utils import verify_password, create_access_token
from app.backend.utils.dependencies import get_current_user

router = APIRouter(prefix="/api/auth", tags=["auth"])

class LoginRequest(BaseModel):
    email: str       # We use this field as "username / ID"
    password: str


@router.post("/login")
def login(request: LoginRequest):
    username = request.email.strip().upper()   # e.g. "cust00001" → "CUST00001"
    password = request.password.strip()

    # ── 1. Match against Customers ──────────────────────────────────────────
    customers = load_csv("customers.csv")
    for cust in customers:
        cid = cust.get("Customer_ID", "").strip().upper()
        if cid == username:
            pwd_hash = cust.get("password_hash", "")
            if not verify_password(password, pwd_hash):
                raise HTTPException(status_code=401, detail="Invalid password.")
                
            payload = {
                "sub": cid,
                "role": "customer",
                "name": f"Customer {cid}"
            }
            token = create_access_token(data=payload)
            
            return {
                "token":   token,
                "user_id": cid,
                "name":    f"Customer {cid}",
                "email":   f"{cid.lower()}@hdfcergo.com",
                "role":    "customer",
                "policy_id": cust.get("Policy_ID", ""),
                "age":     cust.get("Age", ""),
                "gender":  cust.get("Gender", ""),
            }

    # ── 2. Match against Employees ──────────────────────────────────────────
    employees = load_csv("employees.csv")
    for emp in employees:
        eid = emp.get("Employee_ID", "").strip().upper()
        if eid == username:
            pwd_hash = emp.get("password_hash", "")
            if not verify_password(password, pwd_hash):
                raise HTTPException(status_code=401, detail="Invalid password.")
                
            role_raw = emp.get("Role", "Claim Reviewer")
            role_map = {
                "Medical Reviewer": "reviewer",
                "Fraud Analyst":    "reviewer",
                "Claim Reviewer":   "reviewer",
                "Senior Approver":  "admin",
            }
            mapped_role = role_map.get(role_raw, "reviewer")
            
            payload = {
                "sub": eid,
                "role": mapped_role,
                "name": emp.get("Employee_Name", eid)
            }
            token = create_access_token(data=payload)
            
            return {
                "token":   token,
                "user_id": eid,
                "name":    emp.get("Employee_Name", eid),
                "email":   f"{eid.lower()}@hdfcergo.com",
                "role":    mapped_role,
                "job_role": role_raw,
            }

    # ── 3. Match against Hospitals ──────────────────────────────────────────
    hospitals = load_csv("hospitals.csv")
    for hosp in hospitals:
        hid = hosp.get("Hospital_ID", "").strip().upper()
        if hid == username:
            pwd_hash = hosp.get("password_hash", "")
            if not verify_password(password, pwd_hash):
                raise HTTPException(status_code=401, detail="Invalid password.")
                
            payload = {
                "sub": hid,
                "role": "hospital_staff",
                "name": hosp.get("Hospital_Name", f"Hospital {hid}")
            }
            token = create_access_token(data=payload)
            
            return {
                "token":   token,
                "user_id": hid,
                "name":    hosp.get("Hospital_Name", f"Hospital {hid}"),
                "email":   f"{hid.lower()}@hdfcergo-network.com",
                "role":    "hospital_staff",
                "city":    hosp.get("City", ""),
                "tier":    hosp.get("Tier", ""),
                "status":  hosp.get("Network_Status", "In-Network")
            }

    raise HTTPException(
        status_code=404,
        detail=f"User '{username}' not found. Use a valid ID (CUST..., EMP..., or HOSP...)."
    )

@router.get("/me")
def get_current_session(current_user: Dict[str, Any] = Depends(get_current_user)):
    """Validates the current JWT token and returns the payload."""
    return current_user
