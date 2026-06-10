from pydantic import BaseModel
from typing import List, Optional, Dict, Any

class DocumentInfo(BaseModel): #For storing document details in the claim
    document_type: str
    filename: str
    file_size: int
    content_type: str
    extracted_text: Optional[str] = None
    classified_type: Optional[str] = None

class ClaimCreate(BaseModel):  #for input for user
    customer_id: str
    claim_type: str
    plan_id: str
    claim_amount: float
    diagnosis: str
    hospital_name: str
    documents: List[Dict[str, Any]] = []

class Claim(BaseModel): #For output /database/display on frontend
    claim_id: str
    customer_id: str
    claim_type: str
    plan_id: str
    claim_amount: float
    diagnosis: str
    hospital_name: str
    status: str
    created_at: str
    documents: List[Dict[str, Any]] = []
