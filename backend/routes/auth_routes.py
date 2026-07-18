"""
auth_routes.py - POST /api/login
"""

from flask import Blueprint, request, jsonify
from ..utils.auth import verify_credentials, generate_token
from ..database import log_event

auth_bp = Blueprint("auth_bp", __name__)


@auth_bp.route("/login", methods=["POST"])
def login():
    payload = request.get_json(silent=True) or {}
    username = payload.get("username", "").strip()
    password = payload.get("password", "")

    if not username or not password:
        return jsonify({"success": False, "message": "Username and password are required."}), 400

    user = verify_credentials(username, password)
    if not user:
        log_event("WARNING", f"Failed login attempt for '{username}'", "/api/login")
        return jsonify({"success": False, "message": "Invalid username or password."}), 401

    token = generate_token(username)
    log_event("INFO", f"User '{username}' logged in", "/api/login")
    return jsonify({
        "success": True,
        "message": "Login successful.",
        "token": token,
        "user": {"username": user["username"], "role": user["role"]},
    })
