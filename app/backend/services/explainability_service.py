"""
explainability_service.py
─────────────────────────────────────────────────────────────────
XAI Layer — Explainable AI for Claim Assessments

Uses Gemini to generate a human-readable "reasoning chain" that
explains WHY the AI made a specific decision. This provides
transparency for human reviewers.
"""

import os
import json
from typing import Dict, Any, Optional
from app.backend.utils.logger import get_logger

logger = get_logger("xai_service")

class ExplainabilityService:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")

    def generate_explanation(self, 
                             claim_data: Dict[str, Any], 
                             ml_results: Dict[str, Any], 
                             rag_context: list,
                             decision: str) -> Dict[str, Any]:
        """
        Generates an XAI report explaining the AI's reasoning.
        """
        if not self.api_key:
            return self._mock_explanation(decision)

        prompt = f"""You are an Explainable AI (XAI) agent for a medical insurance claim pre-assessment system.
Your job is to explain WHY the AI system recommended the decision: "{decision}".

Input Data:
1. Claim Details:
{json.dumps(claim_data, indent=2)}

2. ML & Fraud Analysis Results:
{json.dumps(ml_results, indent=2)}

3. Policy Guidelines Context (RAG):
{json.dumps([c['chunk']['text'] for c in rag_context[:2]], indent=2)}

Generate a structured JSON response with the following fields:
{{
  "decision_summary": "A 1-2 sentence summary of the recommendation.",
  "reasoning_chain": [
    "Step 1: Analyzed claim amount...",
    "Step 2: Checked fraud indicators...",
    "Step 3: Verified policy limits..."
  ],
  "key_factors": [
    {{"factor": "Amount Anomaly", "contribution": "High", "description": "The claim amount is higher than expected."}}
  ],
  "confidence_score": 85
}}

Return ONLY valid JSON. No markdown fences."""

        try:
            from google import genai
            client = genai.Client(api_key=self.api_key)
            response = client.models.generate_content(
                model="gemini-2.0-flash",
                contents=prompt
            )
            raw = response.text.strip()
            # Clean up markdown
            if raw.startswith("```"):
                lines = raw.split("\n")
                raw = "\n".join(lines[1:-1])
                
            explanation = json.loads(raw)
            logger.info("Successfully generated XAI explanation.")
            return explanation
            
        except Exception as e:
            logger.error(f"Failed to generate XAI explanation: {e}")
            return self._mock_explanation(decision)

    def _mock_explanation(self, decision: str) -> Dict[str, Any]:
        return {
            "decision_summary": f"The system recommends {decision} based on standard rule checks.",
            "reasoning_chain": [
                "1. Verified claim details against customer policy.",
                "2. Ran heuristic fraud and anomaly checks.",
                "3. Concluded recommendation based on scoring thresholds."
            ],
            "key_factors": [
                {"factor": "Rule-based Assessment", "contribution": "High", "description": "Fallback mock assessment used."}
            ],
            "confidence_score": 70
        }
