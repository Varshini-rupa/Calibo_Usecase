"""
anomaly_detection_service.py
─────────────────────────────────────────────────────────────────
ML Layer — Anomaly Detection (Isolation Forest)

Uses scikit-learn's IsolationForest to detect statistical outliers
in claim amounts, based on age, gender, and claim amount patterns.
"""

import os
import numpy as np
from typing import Dict, Any
from app.backend.utils.logger import get_logger

try:
    from sklearn.ensemble import IsolationForest
    import joblib
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False

logger = get_logger("anomaly_service")

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
MODEL_DIR = os.path.join(BASE_DIR, "models")
os.makedirs(MODEL_DIR, exist_ok=True)


class AnomalyDetectionService:
    def __init__(self):
        self.model_path = os.path.join(MODEL_DIR, "isolation_forest.joblib")
        self.model = None
        self.is_trained = False
        self._load_or_train_dummy_model()

    def _load_or_train_dummy_model(self):
        """Loads the saved model or trains a dummy one if it doesn't exist."""
        if not SKLEARN_AVAILABLE:
            logger.warning("scikit-learn not available. Anomaly detection will run in mock mode.")
            return

        if os.path.exists(self.model_path):
            try:
                self.model = joblib.load(self.model_path)
                self.is_trained = True
                logger.info("Loaded existing IsolationForest model.")
            except Exception as e:
                logger.error(f"Failed to load model: {e}")
        
        if not self.is_trained:
            logger.info("Training a default IsolationForest model on synthetic baseline data...")
            # Generate synthetic baseline data (Age, Gender[0/1], Amount)
            # Normal claims are typically 10,000 - 150,000
            np.random.seed(42)
            n_samples = 1000
            
            ages = np.random.normal(45, 15, n_samples)
            ages = np.clip(ages, 18, 90)
            
            genders = np.random.randint(0, 2, n_samples)
            
            # Normal amounts clustered around 50k
            amounts = np.random.normal(50000, 20000, n_samples)
            amounts = np.clip(amounts, 5000, 250000)
            
            X_train = np.column_stack((ages, genders, amounts))
            
            try:
                self.model = IsolationForest(contamination=0.05, random_state=42)
                self.model.fit(X_train)
                joblib.dump(self.model, self.model_path)
                self.is_trained = True
                logger.info("Default model trained and saved.")
            except Exception as e:
                logger.error(f"Failed to train dummy model: {e}")

    def detect_anomaly(self, claim_data: Dict[str, Any], customer_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Predicts if a claim is an anomaly using the trained IsolationForest.
        """
        amount = float(claim_data.get("claim_amount", 0) or 0)
        age    = float(customer_data.get("Age", 30) or 30)
        
        # Gender encoding: Male=1, Female=0
        gender_str = str(customer_data.get("Gender", "")).lower()
        gender = 1 if gender_str == "male" else 0

        # Run model
        is_anomaly = False
        anomaly_score = 0.0
        
        if SKLEARN_AVAILABLE and self.is_trained and self.model:
            try:
                X_test = np.array([[age, gender, amount]])
                
                # Predict: -1 is anomaly, 1 is normal
                prediction = self.model.predict(X_test)[0]
                
                # Score: lower is more anomalous (typically negative for anomalies)
                raw_score = self.model.decision_function(X_test)[0]
                
                is_anomaly = (prediction == -1)
                
                # Map raw score [-0.5, 0.5] to 0-100 anomaly confidence scale
                # If score is very negative, confidence is high (closer to 100)
                mapped_score = min(max(0, (0.2 - raw_score) * 150), 100)
                anomaly_score = round(mapped_score, 1)
                
                logger.info(f"IsolationForest: pred={prediction}, raw_score={raw_score:.3f} -> anomaly={is_anomaly}")
            except Exception as e:
                logger.error(f"Anomaly detection prediction failed: {e}")
                is_anomaly, anomaly_score = self._mock_fallback(amount)
        else:
            is_anomaly, anomaly_score = self._mock_fallback(amount)

        reason = None
        if is_anomaly:
            reason = f"Statistical anomaly detected. Claim amount ₹{amount:,.2f} is unusually high or out of distribution for patient profile."

        return {
            "is_anomaly": is_anomaly,
            "anomaly_score": anomaly_score,
            "reason": reason
        }

    def _mock_fallback(self, amount: float):
        """Fallback heuristics if ML is unavailable."""
        if amount > 300000:
            return True, 85.0
        elif amount > 150000:
            return True, 60.0
        return False, 10.0
