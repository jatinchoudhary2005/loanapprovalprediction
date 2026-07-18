"""
dashboard_routes.py - GET /api/dashboard, GET /api/statistics, GET /api/model-info
"""

import json
import os
from collections import Counter
from flask import Blueprint, jsonify
from ..database import get_connection
from ..utils.predictor import get_metrics
from ..config import Config

dashboard_bp = Blueprint("dashboard_bp", __name__)


@dashboard_bp.route("/dashboard", methods=["GET"])
def dashboard():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM PredictionHistory").fetchall()
    conn.close()

    total = len(rows)
    approved = sum(1 for r in rows if r["prediction"] == "Approved")
    rejected = total - approved

    avg_income = round(sum((r["applicant_income"] or 0) for r in rows) / total, 2) if total else 0
    avg_loan = round(sum((r["loan_amount"] or 0) for r in rows) / total, 2) if total else 0

    property_counter = Counter(r["property_area"] for r in rows if r["property_area"])
    education_counter = Counter(r["education"] for r in rows if r["education"])

    most_common_property = property_counter.most_common(1)[0][0] if property_counter else "N/A"
    most_common_education = education_counter.most_common(1)[0][0] if education_counter else "N/A"

    # Daily prediction counts (last created_at date grouping)
    daily_counts = Counter((r["created_at"] or "")[:10] for r in rows)
    daily_trend = [{"date": d, "count": c} for d, c in sorted(daily_counts.items())]

    recent = sorted(rows, key=lambda r: r["created_at"] or "", reverse=True)[:5]
    recent_list = [dict(r) for r in recent]

    return jsonify({
        "success": True,
        "data": {
            "total_predictions": total,
            "approved": approved,
            "rejected": rejected,
            "approval_percentage": round((approved / total) * 100, 2) if total else 0,
            "rejection_percentage": round((rejected / total) * 100, 2) if total else 0,
            "average_income": avg_income,
            "average_loan_amount": avg_loan,
            "most_common_property_area": most_common_property,
            "most_common_education": most_common_education,
            "daily_prediction_trend": daily_trend,
            "recent_predictions": recent_list,
        }
    })


@dashboard_bp.route("/statistics", methods=["GET"])
def statistics():
    """Detailed EDA-style statistics computed from the training dataset."""
    import pandas as pd
    dataset_path = os.path.join(Config.DATASET_DIR, "loan_data.csv")
    df = pd.read_csv(dataset_path)

    def _clean_counts(series):
        return {str(k): int(v) for k, v in series.value_counts(dropna=True).items()}

    stats = {
        "dataset_size": len(df),
        "loan_status_distribution": _clean_counts(df["Loan_Status"]),
        "gender_distribution": _clean_counts(df["Gender"]),
        "education_distribution": _clean_counts(df["Education"]),
        "property_area_distribution": _clean_counts(df["Property_Area"]),
        "credit_history_distribution": _clean_counts(df["Credit_History"]),
        "income_stats": {
            "mean": float(round(df["ApplicantIncome"].mean(), 2)),
            "median": float(round(df["ApplicantIncome"].median(), 2)),
            "min": float(round(df["ApplicantIncome"].min(), 2)),
            "max": float(round(df["ApplicantIncome"].max(), 2)),
        },
        "loan_amount_stats": {
            "mean": float(round(df["LoanAmount"].mean(skipna=True), 2)),
            "median": float(round(df["LoanAmount"].median(skipna=True), 2)),
            "min": float(round(df["LoanAmount"].min(skipna=True), 2)),
            "max": float(round(df["LoanAmount"].max(skipna=True), 2)),
        },
    }
    return jsonify({"success": True, "data": stats})


@dashboard_bp.route("/model-info", methods=["GET"])
def model_info():
    metrics = get_metrics()
    return jsonify({"success": True, "data": metrics})
