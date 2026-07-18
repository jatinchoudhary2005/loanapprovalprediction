"""
app.py - Flask application entry point for the Loan Approval Prediction System.

Run:  python app.py   (from the backend/ directory, or `python backend/app.py` from root)
"""

import os
import sys
import logging

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS

from backend.config import Config
from backend.database import init_db, log_event
from backend.routes.predict_routes import predict_bp
from backend.routes.history_routes import history_bp
from backend.routes.dashboard_routes import dashboard_bp
from backend.routes.auth_routes import auth_bp

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")
CHARTS_DIR = os.path.join(BASE_DIR, "charts")

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("loan-approval-api")


def create_app():
    app = Flask(
        __name__,
        template_folder=os.path.join(FRONTEND_DIR, "templates"),
        static_folder=os.path.join(FRONTEND_DIR, "static"),
        static_url_path="/static",
    )
    app.config.from_object(Config)
    CORS(app)

    init_db()

    app.register_blueprint(predict_bp, url_prefix="/api")
    app.register_blueprint(history_bp, url_prefix="/api")
    app.register_blueprint(dashboard_bp, url_prefix="/api")
    app.register_blueprint(auth_bp, url_prefix="/api")

    # ---------- Page routes (server-rendered frontend) ----------
    from flask import render_template

    @app.route("/")
    def landing_page():
        return render_template("index.html")

    @app.route("/predict")
    def predict_page():
        return render_template("predict.html")

    @app.route("/dashboard")
    def dashboard_page():
        return render_template("dashboard.html")

    @app.route("/history")
    def history_page():
        return render_template("history.html")

    @app.route("/about")
    def about_page():
        return render_template("about.html")

    @app.route("/admin/login")
    def admin_login_page():
        return render_template("admin_login.html")

    @app.route("/admin")
    def admin_page():
        return render_template("admin.html")

    @app.route("/charts/<path:filename>")
    def charts(filename):
        return send_from_directory(CHARTS_DIR, filename)

    # ---------- Error handlers ----------
    @app.errorhandler(404)
    def not_found(e):
        if "/api/" in str(e) or (hasattr(e, "description") and "api" in str(e.description).lower()):
            return jsonify({"success": False, "message": "Endpoint not found."}), 404
        return render_template("404.html"), 404

    @app.errorhandler(500)
    def server_error(e):
        log_event("ERROR", str(e), "unhandled")
        return jsonify({"success": False, "message": "Internal server error."}), 500

    @app.route("/api/health")
    def health():
        return jsonify({"success": True, "message": "Loan Approval Prediction API is running."})

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=Config.DEBUG)
