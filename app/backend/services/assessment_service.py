import os
import re
import json
from typing import Dict, Any, List, Optional
from app.backend.utils.logger import get_logger
from app.backend.utils.csv_loader import load_csv
from app.backend.services.policy_service import validate_claim_against_policy, get_policy_name
from app.backend.services.rag_service import RAGService
from app.backend.services.nlp_service import NLPService
from app.backend.services.fraud_detection_service import FraudDetectionService
from app.backend.services.anomaly_detection_service import AnomalyDetectionService
from app.backend.services.explainability_service import ExplainabilityService
from app.backend.services.responsible_ai_service import ResponsibleAIService

logger = get_logger("assessment_service")


def get_uploaded_docs_for_claim(claim_id: str) -> Dict[str, str]:
    """Reads uploaded_documents_repository.csv and returns {Document_Type: Status}"""
    rows = load_csv("uploaded_documents_repository.csv")
    docs = {}
    for row in rows:
        if row.get("Claim_ID", "").strip() == claim_id:
            doc_type = row.get("Document_Type", "").strip()
            status   = row.get("Status", "").strip()
            if doc_type:
                docs[doc_type] = status
    return docs

def get_customer_data(customer_id: str) -> Dict[str, Any]:
    rows = load_csv("customers.csv")
    for row in rows:
        if row.get("Customer_ID", "").strip().upper() == customer_id.strip().upper():
            return row
    return {}

DOC_NAME_MAP = {
    "Insurance Card":    "health_id",
    "Aadhaar":           "id_proof",
    "Discharge Summary": "discharge_summary",
    "Hospital Bill":     "final_hospital_bill",
    "Lab Report":        "diagnostic_reports",
}

class AssessmentService:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.rag_service = RAGService(api_key=self.api_key)
        self.nlp_service = NLPService(api_key=self.api_key)
        self.fraud_service = FraudDetectionService()
        self.anomaly_service = AnomalyDetectionService()
        self.xai_service = ExplainabilityService(api_key=self.api_key)
        self.rai_service = ResponsibleAIService()

    def run_pre_assessment(self, claim: Dict[str, Any]) -> Dict[str, Any]:
        """Runs the complete pre-assessment pipeline including ML, XAI, and RAI."""
        claim_id     = claim.get("claim_id", "")
        claim_type   = claim.get("claim_type", "cashless").lower()
        plan_id      = claim.get("plan_id", "")
        claim_amount = float(claim.get("claim_amount", 0))
        diagnosis    = claim.get("diagnosis", "")
        hospital_id  = claim.get("hospital_id", "")
        hospital_name = claim.get("hospital_name", hospital_id)
        customer_id  = claim.get("customer_id", "")
        uploaded_docs_input = claim.get("documents", [])

        # Fetch full customer data for ML layers
        customer_data = get_customer_data(customer_id)

        # ─────────────────────────────────────────────────────────
        # 1. DOCUMENT VERIFICATION
        # ─────────────────────────────────────────────────────────
        checklist_file = "cashless_checklist.csv" if claim_type == "cashless" else "reimbursement_checklist.csv"
        checklist_rules = load_csv(checklist_file)

        repo_docs = get_uploaded_docs_for_claim(claim_id) if claim_id else {}

        if repo_docs:
            uploaded_types = set()
            for doc_name, status in repo_docs.items():
                if status.lower() == "uploaded":
                    internal_key = DOC_NAME_MAP.get(doc_name, doc_name.lower().replace(" ", "_"))
                    uploaded_types.add(internal_key)
        else:
            uploaded_types = {d.get("classified_type") for d in uploaded_docs_input if d.get("classified_type")}

        missing_docs = []
        has_missing_mandatory = False

        for doc_rule in checklist_rules:
            doc_type     = doc_rule.get("document_type", "")
            display_name = doc_rule.get("display_name", "")
            is_mandatory = doc_rule.get("is_mandatory", "false").lower() == "true"
            is_uploaded  = doc_type in uploaded_types

            if repo_docs and not is_uploaded:
                for doc_name, status in repo_docs.items():
                    if status.lower() == "uploaded" and doc_name.lower() in display_name.lower():
                        is_uploaded = True
                        break

            status = "Uploaded" if is_uploaded else ("Missing" if is_mandatory else "Not Provided (Optional)")

            if is_mandatory and not is_uploaded:
                has_missing_mandatory = True

            missing_docs.append({
                "document_type": doc_type,
                "display_name":  display_name,
                "is_mandatory":  is_mandatory,
                "status":        status,
                "uploaded":      is_uploaded
            })

        extra_docs = [{"document": k, "status": v} for k, v in repo_docs.items()]

        # ─────────────────────────────────────────────────────────
        # 2. NLP ENTITY CONSISTENCY
        # ─────────────────────────────────────────────────────────
        # Mocking extracted entities from uploaded docs (normally output from OCR -> NLP)
        doc_entities = []
        if claim_amount > 0:
             doc_entities.append({
                 "_doc_type": "Hospital Bill", 
                 "total_amount": claim_amount,
                 "diagnosis": diagnosis,
                 "hospital_name": hospital_name
             })
        
        consistency_data = self.nlp_service.validate_consistency(claim, doc_entities)

        # ─────────────────────────────────────────────────────────
        # 3. ML FRAUD & ANOMALY DETECTION
        # ─────────────────────────────────────────────────────────
        fraud_analysis = self.fraud_service.analyze_claim(claim, consistency_data, customer_history=[])
        anomaly_analysis = self.anomaly_service.detect_anomaly(claim, customer_data)

        # ─────────────────────────────────────────────────────────
        # 4. POLICY VALIDATION
        # ─────────────────────────────────────────────────────────
        policy_result = validate_claim_against_policy(
            claim_amount=claim_amount, plan_id=plan_id, diagnosis=diagnosis,
            hospital_id=hospital_id, claim_type=claim_type
        )
        findings         = policy_result.get("findings", [])
        is_coverage_valid = policy_result.get("is_valid", True)
        policy_rules     = policy_result.get("policy_rules", {})
        plan_name        = policy_result.get("plan_name", plan_id)

        # ─────────────────────────────────────────────────────────
        # 5. RAG RETRIEVAL
        # ─────────────────────────────────────────────────────────
        rag_query = f"HDFC ERGO {plan_id} {plan_name} {diagnosis} limit room rent waiting period exclusion co-payment"
        retrieved_chunks = self.rag_service.retrieve(rag_query, top_k=3)
        rag_context_text = "\n\n".join([f"Source: {c['chunk']['source']}\nContent: {c['chunk']['text']}" for c in retrieved_chunks])

        # ─────────────────────────────────────────────────────────
        # 6. RECOMMENDATION LOGIC
        # ─────────────────────────────────────────────────────────
        recommendation = "Ready for Review"
        if has_missing_mandatory:
            recommendation = "Need Additional Documents"
        elif not is_coverage_valid or fraud_analysis["fraud_score"] >= 60 or anomaly_analysis["is_anomaly"]:
            recommendation = "Escalate"

        coverage_limit_val = policy_rules.get("coverage_limit", "500000")
        copay_percentage_val = policy_rules.get("copay_percentage", "10")

        # ─────────────────────────────────────────────────────────
        # 7. EXPLAINABLE AI (XAI)
        # ─────────────────────────────────────────────────────────
        ml_results_for_xai = {
            "fraud": fraud_analysis,
            "anomaly": anomaly_analysis,
            "consistency": consistency_data
        }
        xai_report = self.xai_service.generate_explanation(claim, ml_results_for_xai, retrieved_chunks, recommendation)

        # ─────────────────────────────────────────────────────────
        # 8. RESPONSIBLE AI (RAI)
        # ─────────────────────────────────────────────────────────
        rai_audit = self.rai_service.audit_assessment(claim, customer_data, xai_report)

        # Append RAI disclaimers to reviewer notes
        reviewer_notes = xai_report.get("decision_summary", "")
        if rai_audit["disclaimers"]:
            reviewer_notes += " | " + " | ".join(rai_audit["disclaimers"])

        # Compile final report
        report = {
            "claim_summary": {
                "claim_id":     claim_id,
                "claim_type":   claim_type.upper(),
                "patient_name": "Customer " + customer_id,
                "claim_amount": claim_amount,
                "diagnosis":    diagnosis,
                "hospital":     hospital_name,
                "plan_name":    plan_name,
            },
            "document_status": extra_docs,
            "missing_documents": [{"display_name": d["display_name"], "status": d["status"], "is_mandatory": d["is_mandatory"]} for d in missing_docs],
            "policy_findings": findings,
            "coverage_check": {
                "is_valid":          is_coverage_valid,
                "coverage_limit":    float(coverage_limit_val) if str(coverage_limit_val).isdigit() else 500000,
                "claim_amount":      claim_amount,
                "copay_percentage":  float(copay_percentage_val) if str(copay_percentage_val).isdigit() else 10.0,
                "plan_name":         plan_name,
            },
            "rag_context": [{"text": c['chunk']['text'], "source": c['chunk']['source']} for c in retrieved_chunks],
            "recommendation":  recommendation,
            "reviewer_notes":  reviewer_notes,
            
            # New Intelligence Layers
            "ml_analysis": {
                "fraud_detection": fraud_analysis,
                "anomaly_detection": anomaly_analysis,
                "nlp_consistency": consistency_data
            },
            "xai_report": xai_report,
            "rai_audit": rai_audit
        }

        return report
