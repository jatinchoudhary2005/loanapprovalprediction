"""
predictor.py
-------------
Loads the trained model + preprocessing artifacts and exposes a
`predict(payload)` function used by the /predict API.
"""

import os
import json
import joblib
import numpy as np
import pandas as pd
from ..config import Config

MODELS_DIR = Config.MODELS_DIR

_model = None
_scaler = None
_encoders = None
_feature_columns = None
_scale_columns = None
_metrics = None


def _load_artifacts():
    global _model, _scaler, _encoders, _feature_columns, _scale_columns, _metrics
    if _model is not None:
        return
    _model = joblib.load(os.path.join(MODELS_DIR, "best_model.pkl"))
    _scaler = joblib.load(os.path.join(MODELS_DIR, "scaler.pkl"))
    _encoders = joblib.load(os.path.join(MODELS_DIR, "encoders.pkl"))
    _feature_columns = joblib.load(os.path.join(MODELS_DIR, "feature_columns.pkl"))
    _scale_columns = joblib.load(os.path.join(MODELS_DIR, "scale_columns.pkl"))
    with open(os.path.join(MODELS_DIR, "metrics.json")) as f:
        _metrics = json.load(f)


def get_metrics():
    _load_artifacts()
    return _metrics


def _safe_label_encode(column, value):
    le = _encoders[column]
    value = str(value)
    if value in le.classes_:
        return int(le.transform([value])[0])
    # Unseen category fallback -> most frequent class (index 0 after sort) 
    return 0


def _engineer(payload):
    dependents_raw = str(payload.get("dependents", "0"))
    dep_num = 3 if dependents_raw == "3+" else int(dependents_raw or 0)

    applicant_income = float(payload.get("applicant_income", 0) or 0)
    coapplicant_income = float(payload.get("coapplicant_income", 0) or 0)
    loan_amount = float(payload.get("loan_amount", 0) or 0)
    loan_term = float(payload.get("loan_amount_term", 360) or 360)
    age = float(payload.get("age", 30) or 30)
    employment_years = float(payload.get("employment_years", 0) or 0)
    savings = float(payload.get("savings", 0) or 0)
    credit_score = float(payload.get("credit_score", 650) or 650)

    total_income = applicant_income + coapplicant_income
    monthly_emi = payload.get("monthly_emi")
    if monthly_emi in (None, "", 0):
        monthly_emi = (loan_amount * 1000) / loan_term if loan_term else 0
    monthly_emi = float(monthly_emi)

    income_per_dependent = total_income / (dep_num + 1)
    loan_to_income_ratio = (loan_amount * 1000) / (total_income + 1)
    emi_ratio = monthly_emi / ((total_income / 12) + 1)
    employment_stability = employment_years / (age - 18 + 1) if age > 18 else 0
    savings_ratio = savings / (total_income + 1)
    credit_utilization = 1 - (credit_score - 300) / 600

    return {
        "Gender": _safe_label_encode("Gender", payload.get("gender", "Male")),
        "Age": age,
        "Married": _safe_label_encode("Married", payload.get("married", "No")),
        "Dependents": dep_num,
        "Education": _safe_label_encode("Education", payload.get("education", "Graduate")),
        "Employment_Status": _safe_label_encode("Employment_Status", payload.get("employment_status", "Employed")),
        "Self_Employed": _safe_label_encode("Self_Employed", payload.get("self_employed", "No")),
        "ApplicantIncome": applicant_income,
        "CoapplicantIncome": coapplicant_income,
        "LoanAmount": loan_amount,
        "Loan_Amount_Term": loan_term,
        "Credit_History": float(payload.get("credit_history", 1)),
        "Property_Area": _safe_label_encode("Property_Area", payload.get("property_area", "Urban")),
        "Existing_Loan": _safe_label_encode("Existing_Loan", payload.get("existing_loan", "No")),
        "Monthly_EMI": monthly_emi,
        "Savings": savings,
        "Employment_Years": employment_years,
        "Credit_Score": credit_score,
        "Total_Income": total_income,
        "Income_Per_Dependent": income_per_dependent,
        "Loan_To_Income_Ratio": loan_to_income_ratio,
        "EMI_Ratio": emi_ratio,
        "Employment_Stability_Score": employment_stability,
        "Savings_Ratio": savings_ratio,
        "Credit_Utilization": credit_utilization,
    }


def _generate_reasons(payload, row, probability):
    reasons = []
    credit_history = float(payload.get("credit_history", 1))
    if credit_history == 1:
        reasons.append("Positive credit history strongly supports approval")
    else:
        reasons.append("Poor/absent credit history is the biggest risk factor")

    if row["EMI_Ratio"] > 0.5:
        reasons.append("EMI-to-income ratio is high, increasing repayment risk")
    else:
        reasons.append("EMI-to-income ratio is within a healthy range")

    if row["Total_Income"] >= 50000:
        reasons.append("Strong combined applicant/co-applicant income")
    elif row["Total_Income"] < 20000:
        reasons.append("Relatively low combined income may limit approval odds")

    if payload.get("education") == "Graduate":
        reasons.append("Graduate education is a positive contributing factor")

    if payload.get("existing_loan") == "Yes":
        reasons.append("An existing loan slightly increases financial risk")

    if row["Credit_Score"] >= 700:
        reasons.append("Good credit score improves approval probability")
    elif row["Credit_Score"] < 600:
        reasons.append("Low credit score negatively impacts approval probability")

    return reasons[:5]


def predict(payload: dict) -> dict:
    _load_artifacts()

    engineered = _engineer(payload)
    row_df = pd.DataFrame([engineered])[_feature_columns]

    scaled = row_df.copy()
    scaled[_scale_columns] = _scaler.transform(row_df[_scale_columns])

    pred = _model.predict(scaled)[0]
    if hasattr(_model, "predict_proba"):
        proba = _model.predict_proba(scaled)[0]
        approval_probability = float(proba[1]) * 100
    else:
        approval_probability = float(pred) * 100

    approved = bool(pred == 1)
    confidence = approval_probability if approved else (100 - approval_probability)

    top_features = list(_metrics.get("feature_importance", {}).items())[:5]
    reasons = _generate_reasons(payload, engineered, approval_probability)

    recommendation = (
        "Applicant meets the model's approval criteria. Proceed with standard documentation checks."
        if approved else
        "Applicant currently does not meet approval criteria. Consider improving credit history, "
        "reducing requested loan amount, or adding a co-applicant to strengthen the profile."
    )

    return {
        "prediction": "Approved" if approved else "Rejected",
        "approval_probability": round(approval_probability, 2),
        "confidence_score": round(confidence, 2),
        "reasons": reasons,
        "top_influencing_features": [{"feature": f, "importance": round(v, 4)} for f, v in top_features],
        "recommendation": recommendation,
        "model_used": _metrics.get("best_model", "Unknown"),
    }
