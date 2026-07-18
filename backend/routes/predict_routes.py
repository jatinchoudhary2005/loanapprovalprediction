"""
predict_routes.py - POST /api/predict
"""

from flask import Blueprint, request, jsonify
from ..database import get_connection, log_event
from ..utils.predictor import predict as run_prediction

predict_bp = Blueprint("predict_bp", __name__)

REQUIRED_FIELDS = ["gender", "married", "dependents", "education", "employment_status",
                    "self_employed", "applicant_income", "loan_amount",
                    "loan_amount_term", "credit_history", "property_area"]


@predict_bp.route("/predict", methods=["POST"])
def predict_endpoint():
    payload = request.get_json(silent=True) or {}

    missing = [f for f in REQUIRED_FIELDS if payload.get(f) in (None, "")]
    if missing:
        return jsonify({
            "success": False,
            "message": f"Missing required fields: {', '.join(missing)}"
        }), 400

    try:
        applicant_income = float(payload.get("applicant_income"))
        loan_amount = float(payload.get("loan_amount"))
        loan_term = float(payload.get("loan_amount_term"))
        if applicant_income < 0 or loan_amount <= 0 or loan_term <= 0:
            raise ValueError("Numeric fields must be positive")
    except (TypeError, ValueError):
        return jsonify({"success": False, "message": "Invalid numeric values supplied."}), 400

    try:
        result = run_prediction(payload)
    except Exception as e:
        log_event("ERROR", str(e), "/api/predict")
        return jsonify({"success": False, "message": "Prediction failed.", "error": str(e)}), 500

    # Persist to history
    conn = get_connection()
    conn.execute("""
        INSERT INTO PredictionHistory
        (applicant_name, gender, age, married, dependents, education, employment_status,
         self_employed, applicant_income, coapplicant_income, loan_amount, loan_amount_term,
         credit_history, property_area, existing_loan, monthly_emi, savings, employment_years,
         credit_score, prediction, probability, confidence, model_used)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
    """, (
        payload.get("applicant_name", "Unnamed Applicant"),
        payload.get("gender"),
        payload.get("age"),
        payload.get("married"),
        str(payload.get("dependents")),
        payload.get("education"),
        payload.get("employment_status"),
        payload.get("self_employed"),
        payload.get("applicant_income"),
        payload.get("coapplicant_income", 0),
        payload.get("loan_amount"),
        payload.get("loan_amount_term"),
        payload.get("credit_history"),
        payload.get("property_area"),
        payload.get("existing_loan", "No"),
        payload.get("monthly_emi", 0),
        payload.get("savings", 0),
        payload.get("employment_years", 0),
        payload.get("credit_score", 0),
        result["prediction"],
        result["approval_probability"],
        result["confidence_score"],
        result["model_used"],
    ))
    conn.commit()
    new_id = conn.execute("SELECT last_insert_rowid() as id").fetchone()["id"]
    conn.close()

    log_event("INFO", f"Prediction #{new_id}: {result['prediction']}", "/api/predict")

    result["id"] = new_id
    result["applicant_summary"] = {
        "applicant_income": payload.get("applicant_income"),
        "coapplicant_income": payload.get("coapplicant_income", 0),
        "loan_amount": payload.get("loan_amount"),
        "loan_term": payload.get("loan_amount_term"),
        "credit_history": payload.get("credit_history"),
        "education": payload.get("education"),
        "married": payload.get("married"),
        "dependents": payload.get("dependents"),
        "self_employed": payload.get("self_employed"),
        "property_area": payload.get("property_area"),
    }

    return jsonify({"success": True, "data": result}), 200
