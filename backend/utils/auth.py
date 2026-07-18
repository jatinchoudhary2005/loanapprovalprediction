"""
auth.py - Lightweight token-based auth for the Admin module.
Uses itsdangerous signed tokens (bundled with Flask) instead of a heavy JWT
dependency, but the token format/usage mirrors JWT (Bearer <token>) so it can
be swapped for PyJWT later with no API changes (see PRD future enhancement:
"JWT Login").
"""

import hashlib
from functools import wraps
from flask import request, jsonify, current_app
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired

from ..config import Config
from ..database import get_connection

TOKEN_MAX_AGE = 60 * 60 * 8  # 8 hours


def _serializer():
    return URLSafeTimedSerializer(Config.SECRET_KEY, salt="loan-approval-auth")


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def verify_credentials(username: str, password: str):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM Users WHERE username = ?", (username,))
    user = cur.fetchone()
    conn.close()
    if user and user["password_hash"] == hash_password(password):
        return dict(user)
    return None


def generate_token(username: str) -> str:
    return _serializer().dumps({"username": username})


def decode_token(token: str):
    try:
        data = _serializer().loads(token, max_age=TOKEN_MAX_AGE)
        return data
    except (BadSignature, SignatureExpired):
        return None


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        token = auth_header.replace("Bearer ", "").strip()
        if not token or not decode_token(token):
            return jsonify({"success": False, "message": "Unauthorized. Please log in."}), 401
        return fn(*args, **kwargs)
    return wrapper
