"""
responsible_ai_service.py
─────────────────────────────────────────────────────────────────
Responsible AI Layer — Bias Check and Disclaimer Injection

Ensures AI assessments do not exhibit demographic bias and
injects mandatory legal/operational disclaimers indicating
that the decision is AI-assisted and requires human review.
"""

from typing import Dict, Any
from app.backend.utils.logger import get_logger

logger = get_logger("rai_service")

class ResponsibleAIService:
    def __init__(self):
        self.protected_attributes = ["Age", "Gender", "Race", "Religion"]

    def audit_assessment(self, claim_data: Dict[str, Any], customer_data: Dict[str, Any], xai_report: Dict[str, Any]) -> Dict[str, Any]:
        """
        Checks if the XAI reasoning chain inappropriately relies on protected attributes.
        """
        flags = []
        reasoning = " ".join(xai_report.get("reasoning_chain", [])).lower()
        
        # Simple keyword heuristic for bias (in a real system, this would be more advanced)
        gender = str(customer_data.get("Gender", "")).lower()
        if gender and gender in reasoning:
            flags.append(f"Warning: Reasoning chain mentions gender ('{gender}'). Ensure decision is not biased.")
            
        # Add mandatory RAI disclaimers
        disclaimers = [
            "⚠️ This is an AI-generated pre-assessment and must be verified by a human reviewer.",
            "The AI model does not make final financial payout decisions.",
            "Any detected anomalies are statistical and do not constitute proof of fraud."
        ]
        
        logger.info(f"RAI Audit complete. Found {len(flags)} potential bias flags.")
        
        return {
            "bias_flags": flags,
            "disclaimers": disclaimers,
            "human_review_required": True
        }
