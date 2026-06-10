"""
fraud_detection_service.py
─────────────────────────────────────────────────────────────────
ML Layer — Rule-Based Fraud Detection

Analyzes claim metadata, extracted NLP entities, and history
to flag potentially fraudulent claims based on heuristic rules.
"""

from typing import Dict, Any, List
from app.backend.utils.logger import get_logger

logger = get_logger("fraud_service")


class FraudDetectionService:
    def __init__(self):
        pass

    def analyze_claim(self,
                      claim_data: Dict[str, Any],
                      consistency_data: Dict[str, Any],
                      customer_history: List[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Evaluate a claim for fraud indicators.
        
        Args:
            claim_data: Raw claim submission data
            consistency_data: NLP consistency check results
            customer_history: Optional previous claims for this customer
            
        Returns:
            Dict containing fraud_score (0-100), risk_level (Low/Medium/High),
            and a list of flagged reasons.
        """
        reasons = []
        fraud_score = 0
        
        # 1. Check NLP consistency mismatches
        if not consistency_data.get("is_consistent", True):
            mismatches = consistency_data.get("mismatches", [])
            for m in mismatches:
                if m["type"] == "amount_mismatch":
                    fraud_score += 40
                    reasons.append(m["message"])
                elif m["type"] == "diagnosis_mismatch":
                    fraud_score += 30
                    reasons.append(m["message"])

        # 2. Check claim amount thresholds
        amount = float(claim_data.get("claim_amount", 0) or 0)
        if amount > 500000:
            fraud_score += 20
            reasons.append(f"High claim amount (₹{amount:,.2f}) requires manual review.")
        elif amount > 200000:
            fraud_score += 10

        # 3. Frequent Claims Check (if history provided)
        if customer_history and len(customer_history) > 3:
            recent_claims = [c for c in customer_history if c.get("status") != "Rejected"]
            if len(recent_claims) >= 3:
                fraud_score += 25
                reasons.append("Customer has submitted 3+ claims recently.")

        # 4. Same Hospital / Same Doctor patterns (mock logic for demo)
        # In a real scenario, we would check against a blacklist
        hospital = str(claim_data.get("hospital_name", "")).lower()
        blacklisted_keywords = ["fake", "test", "demo"]
        if any(kw in hospital for kw in blacklisted_keywords):
            fraud_score += 80
            reasons.append("Hospital name matches suspicious keyword list.")

        # Cap score at 100
        fraud_score = min(fraud_score, 100)
        
        # Determine risk level
        if fraud_score >= 60:
            risk_level = "High"
        elif fraud_score >= 30:
            risk_level = "Medium"
        else:
            risk_level = "Low"

        logger.info(f"Fraud analysis complete. Score: {fraud_score}, Risk: {risk_level}")
        
        return {
            "fraud_score": fraud_score,
            "risk_level": risk_level,
            "reasons": reasons
        }
