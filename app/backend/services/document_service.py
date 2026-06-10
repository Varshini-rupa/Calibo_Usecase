import os
import shutil
from typing import Dict, Any, List, Optional
from app.backend.utils.logger import get_logger
from app.backend.utils.validators import validate_file_extension

logger = get_logger("document_service")

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploaded_documents")

if not os.path.exists(UPLOAD_DIR):
    os.makedirs(UPLOAD_DIR)

# Fallback text extractor in case pypdf is missing
def extract_pdf_text(file_path: str) -> str:
    """Extracts text from a PDF file using pypdf."""
    try:
        import pypdf
        reader = pypdf.PdfReader(file_path)
        text = ""
        for page in reader.pages:
            t = page.extract_text()
            if t:
                text += t + "\n"
        return text.strip()
    except ImportError:
        logger.warning("pypdf is not installed. Falling back to mock text extraction.")
        return f"Mock extracted text from PDF: {os.path.basename(file_path)}. Contains policy number, billing details, and patient record."
    except Exception as e:
        logger.error(f"Error reading PDF {file_path}: {str(e)}")
        return f"Error extracting text from PDF: {str(e)}"

def classify_and_extract(filename: str, file_path: str) -> Dict[str, Any]:
    """Classifies document type based on filename heuristics and extracts text content."""
    # Determine extension
    ext = filename.rsplit(".", 1)[1].lower() if "." in filename else ""
    
    # Text extraction
    extracted_text = ""
    if ext == "pdf":
        extracted_text = extract_pdf_text(file_path)
    else:
        # Non-pdf files (images, etc)
        extracted_text = f"Mock OCR content from image file: {filename}. Patient Name: Varshini Sharma. Amount: 125000 INR."
        
    # Heuristic Classification
    filename_lower = filename.lower()
    classified_type = "other"
    
    # Cashless Checklist
    if "pre-auth" in filename_lower or "preauth" in filename_lower:
        classified_type = "pre_auth_form"
    elif "health_id" in filename_lower or "card" in filename_lower or "healthid" in filename_lower:
        classified_type = "health_id"
    elif "policy" in filename_lower:
        classified_type = "policy_number"
    # Reimbursement Checklist
    elif "claim_form" in filename_lower or "claimform" in filename_lower:
        classified_type = "claim_form"
    elif "discharge" in filename_lower:
        classified_type = "discharge_summary"
    elif "itemized" in filename_lower:
        classified_type = "itemized_bill"
    elif "bill" in filename_lower or "invoice" in filename_lower:
        classified_type = "final_hospital_bill"
    elif "receipt" in filename_lower or "payment" in filename_lower:
        classified_type = "payment_receipts"
    elif "pharmacy" in filename_lower or "medicine" in filename_lower:
        classified_type = "pharmacy_bills"
    elif "diagnostic" in filename_lower or "report" in filename_lower or "lab" in filename_lower:
        classified_type = "diagnostic_reports"
    elif "neft" in filename_lower or "bank" in filename_lower or "cheque" in filename_lower:
        classified_type = "neft_details"
    # Shared
    elif "aadhaar" in filename_lower or "pan" in filename_lower or "id_proof" in filename_lower or "aadhar" in filename_lower:
        classified_type = "id_proof"
    elif "prescription" in filename_lower or "rx" in filename_lower:
        classified_type = "prescription"
    elif "diagnosis" in filename_lower or "notes" in filename_lower:
        classified_type = "diagnosis_notes"
    elif "history" in filename_lower or "medical" in filename_lower:
        classified_type = "medical_history"
    elif "accident" in filename_lower:
        classified_type = "accident_doc"
        
    return {
        "filename": filename,
        "file_path": file_path,
        "extracted_text": extracted_text,
        "classified_type": classified_type
    }

def save_uploaded_file(file_content: bytes, filename: str) -> str:
    """Saves uploaded file to UPLOAD_DIR and returns its absolute path."""
    if not validate_file_extension(filename):
        raise ValueError(f"File extension not allowed for file: {filename}")
        
    file_path = os.path.join(UPLOAD_DIR, filename)
    with open(file_path, "wb") as buffer:
        buffer.write(file_content)
        
    return file_path
