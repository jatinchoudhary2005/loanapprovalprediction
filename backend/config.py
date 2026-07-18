"""
config.py - Application configuration (reads from environment variables)
"""

import os
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, ".env"))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "dev-jwt-secret-change-in-production")

    # Database: SQLite by default. Set DB_TYPE=mysql and the MYSQL_* vars to switch.
    DB_TYPE = os.environ.get("DB_TYPE", "sqlite")

    SQLITE_PATH = os.environ.get("SQLITE_PATH", os.path.join(BASE_DIR, "backend", "database.db"))

    MYSQL_HOST = os.environ.get("MYSQL_HOST", "localhost")
    MYSQL_PORT = os.environ.get("MYSQL_PORT", "3306")
    MYSQL_USER = os.environ.get("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "")
    MYSQL_DATABASE = os.environ.get("MYSQL_DATABASE", "loan_approval_db")

    MODELS_DIR = os.path.join(BASE_DIR, "models")
    DATASET_DIR = os.path.join(BASE_DIR, "dataset")

    DEFAULT_ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
    DEFAULT_ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")

    DEBUG = os.environ.get("FLASK_DEBUG", "True") == "True"
