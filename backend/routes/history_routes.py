"""
history_routes.py - GET /api/history, DELETE /api/history/<id>, GET /api/history/export
"""

import csv
import io
from flask import Blueprint, request, jsonify, Response
from ..database import get_connection, log_event

history_bp = Blueprint("history_bp", __name__)


@history_bp.route("/history", methods=["GET"])
def get_history():
    search = request.args.get("search", "").strip()
    status_filter = request.args.get("status", "").strip()  # Approved / Rejected
    page = int(request.args.get("page", 1))
    per_page = int(request.args.get("per_page", 10))

    conn = get_connection()
    query = "SELECT * FROM PredictionHistory WHERE 1=1"
    params = []

    if search:
        query += " AND applicant_name LIKE ?"
        params.append(f"%{search}%")
    if status_filter:
        query += " AND prediction = ?"
        params.append(status_filter)

    count_row = conn.execute(
        query.replace("SELECT *", "SELECT COUNT(*) as c"), params
    ).fetchone()
    total = count_row["c"]

    query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
    params.extend([per_page, (page - 1) * per_page])
    rows = conn.execute(query, params).fetchall()
    conn.close()

    data = [dict(r) for r in rows]
    return jsonify({
        "success": True,
        "data": data,
        "pagination": {
            "page": page,
            "per_page": per_page,
            "total": total,
            "total_pages": max(1, (total + per_page - 1) // per_page),
        }
    })


@history_bp.route("/history/<int:record_id>", methods=["DELETE"])
def delete_history_record(record_id):
    conn = get_connection()
    conn.execute("DELETE FROM PredictionHistory WHERE id = ?", (record_id,))
    conn.commit()
    conn.close()
    log_event("INFO", f"Deleted prediction #{record_id}", "/api/history")
    return jsonify({"success": True, "message": f"Record {record_id} deleted."})


@history_bp.route("/history", methods=["DELETE"])
def clear_history():
    conn = get_connection()
    conn.execute("DELETE FROM PredictionHistory")
    conn.commit()
    conn.close()
    log_event("INFO", "Cleared all prediction history", "/api/history")
    return jsonify({"success": True, "message": "All history cleared."})


@history_bp.route("/history/export", methods=["GET"])
def export_history_csv():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM PredictionHistory ORDER BY created_at DESC").fetchall()
    conn.close()

    output = io.StringIO()
    if rows:
        writer = csv.DictWriter(output, fieldnames=rows[0].keys())
        writer.writeheader()
        for r in rows:
            writer.writerow(dict(r))

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=prediction_history.csv"}
    )
