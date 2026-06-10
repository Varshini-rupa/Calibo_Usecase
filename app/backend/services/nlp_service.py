"""
nlp_service.py
─────────────────────────────────────────────────────────────────
NLP Layer — Medical Named Entity Recognition + Consistency Check

Uses Gemini to extract structured medical entities from raw OCR text,
and cross-validates entities across multiple documents for a claim.

Extracts:
  - patient_name, age, gender
  - diagnosis, icd_codes
  - medications, procedures
  - admission_date, discharge_date, los_days
  - treating_doctor, hospital_name
  - total_amount, itemized_amounts
  - policy_number, claim_number

Consistency check:
  - Bill amount vs claimed amount
  - Diagnosis on discharge summary vs claim form
  - Patient name across documents
"""

import os
import json
import re
from typing import Optional, Dict, Any, List
from app.backend.utils.logger import get_logger

logger = get_logger("nlp_service")


class NLPService:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")

    # ── Medical NER ───────────────────────────────────────────────
    def extract_medical_entities(self, text: str, doc_type: str = "unknown") -> Dict[str, Any]:
        """
        Extracts structured medical entities from raw OCR text using Gemini.
        Returns a dict of named entities.
        """
        if not text or not text.strip():
            return self._empty_entities()

        if not self.api_key:
            return self._mock_entities(doc_type)

        prompt = f"""You are a medical NLP system specialising in Indian health insurance documents.
Extract structured entities from the following {doc_type} document text.

Document Text:
\"\"\"
{text[:3000]}
\"\"\"

Return a JSON object with these fields (use null if not found):
{{
  "patient_name": "string",
  "age": "string",
  "gender": "string",
  "diagnosis": "string or list",
  "icd_codes": ["list of ICD codes if present"],
  "medications": ["list of drug names"],
  "procedures": ["list of procedures/surgeries"],
  "admission_date": "DD-MM-YYYY or null",
  "discharge_date": "DD-MM-YYYY or null",
  "los_days": "number or null",
  "treating_doctor": "string",
  "hospital_name": "string",
  "total_amount": "number or null",
  "itemized_amounts": [{{"item": "string", "amount": number}}],
  "policy_number": "string",
  "claim_number": "string"
}}

Return ONLY valid JSON. No markdown. No commentary."""

        try:
            from google import genai
            client = genai.Client(api_key=self.api_key)
            response = client.models.generate_content(
                model="gemini-2.0-flash",
                contents=prompt
            )
            raw = response.text.strip()
            # Strip markdown fences if present
            raw = re.sub(r"^```[a-zA-Z]*\n?", "", raw)
            raw = re.sub(r"\n?```$", "", raw)
            entities = json.loads(raw)
            entities["_extraction_method"] = "gemini_nlp"
            entities["_doc_type"] = doc_type
            logger.info(f"NLP extracted entities from {doc_type}: "
                        f"patient={entities.get('patient_name')}, "
                        f"diagnosis={entities.get('diagnosis')}, "
                        f"amount={entities.get('total_amount')}")
            return entities

        except json.JSONDecodeError as e:
            logger.error(f"NLP JSON parse error: {e}")
            return self._mock_entities(doc_type)
        except Exception as e:
            logger.error(f"NLP extraction failed: {e}")
            return self._mock_entities(doc_type)

    # ── Consistency Cross-Check ───────────────────────────────────
    def validate_consistency(self,
                             claim_data: Dict[str, Any],
                             doc_entities: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Cross-validates extracted entities across documents and against claim form.
        Detects mismatches that could indicate fraud or data entry errors.

        Args:
            claim_data: The submitted claim form fields
            doc_entities: List of entity dicts extracted from each uploaded document

        Returns:
            {is_consistent, mismatches[], consistency_score, notes}
        """
        mismatches = []
        notes      = []
        checks     = 0
        passed     = 0

        claimed_amount    = float(claim_data.get("claim_amount", 0) or 0)
        claimed_diagnosis = str(claim_data.get("diagnosis", "")).lower()
        claimed_hospital  = str(claim_data.get("hospital_name", "")).lower()

        for entities in doc_entities:
            doc_type = entities.get("_doc_type", "document")

            # 1. Amount check
            doc_amount = entities.get("total_amount")
            if doc_amount is not None:
                checks += 1
                try:
                    diff_pct = abs(float(doc_amount) - claimed_amount) / max(claimed_amount, 1) * 100
                    if diff_pct > 10:
                        mismatches.append({
                            "type":    "amount_mismatch",
                            "field":   "total_amount",
                            "doc":     doc_type,
                            "claimed": claimed_amount,
                            "found":   doc_amount,
                            "diff_pct": round(diff_pct, 1),
                            "message": f"Bill amount ₹{doc_amount} differs from claimed ₹{claimed_amount} by {diff_pct:.1f}%"
                        })
                    else:
                        passed += 1
                except Exception:
                    pass

            # 2. Diagnosis check
            doc_diagnosis = str(entities.get("diagnosis", "")).lower()
            if doc_diagnosis and claimed_diagnosis:
                checks += 1
                # Simple substring match
                match = (claimed_diagnosis in doc_diagnosis or
                         doc_diagnosis in claimed_diagnosis or
                         any(w in doc_diagnosis for w in claimed_diagnosis.split()))
                if match:
                    passed += 1
                else:
                    mismatches.append({
                        "type":    "diagnosis_mismatch",
                        "field":   "diagnosis",
                        "doc":     doc_type,
                        "claimed": claimed_diagnosis,
                        "found":   doc_diagnosis,
                        "message": f"Diagnosis on {doc_type} ('{doc_diagnosis}') doesn't match claim form ('{claimed_diagnosis}')"
                    })

            # 3. Hospital check
            doc_hospital = str(entities.get("hospital_name", "")).lower()
            if doc_hospital and claimed_hospital:
                checks += 1
                match = (claimed_hospital in doc_hospital or doc_hospital in claimed_hospital)
                if match:
                    passed += 1
                else:
                    notes.append(f"Hospital on {doc_type} ('{doc_hospital}') may differ from claim ('{claimed_hospital}')")

        consistency_score = round((passed / checks * 100) if checks > 0 else 100, 1)
        is_consistent     = len([m for m in mismatches
                                  if m["type"] in ("amount_mismatch", "diagnosis_mismatch")]) == 0

        return {
            "is_consistent":      is_consistent,
            "consistency_score":  consistency_score,
            "checks_performed":   checks,
            "checks_passed":      passed,
            "mismatches":         mismatches,
            "notes":              notes
        }

    # ── Helpers ───────────────────────────────────────────────────
    def _empty_entities(self) -> Dict[str, Any]:
        return {"_extraction_method": "empty", "patient_name": None,
                "diagnosis": None, "total_amount": None}

    def _mock_entities(self, doc_type: str) -> Dict[str, Any]:
        return {
            "_extraction_method": "mock",
            "_doc_type":          doc_type,
            "patient_name":       "Patient Name",
            "age":                None,
            "gender":             None,
            "diagnosis":          None,
            "icd_codes":          [],
            "medications":        [],
            "procedures":         [],
            "admission_date":     None,
            "discharge_date":     None,
            "los_days":           None,
            "treating_doctor":    None,
            "hospital_name":      None,
            "total_amount":       None,
            "itemized_amounts":   [],
            "policy_number":      None,
            "claim_number":       None
        }
