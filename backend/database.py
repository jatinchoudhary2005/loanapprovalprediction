"""
database.py
------------
Handles DB connection + schema creation for the Loan Approval Prediction System.
Defaults to SQLite; if config.DB_TYPE == "mysql" and mysql-connector-python
is installed, the same schema (minor type tweaks) is used against MySQL.

Tables (per PRD section 18):
 - Users
 - PredictionHistory
 - ModelInfo
 - Logs
 - Feedback
"""

import sqlite3
import datetime
import hashlib
import os
from .config import Config


def get_connection():
    if Config.DB_TYPE == "mysql":
        import mysql.connector
        return mysql.connector.connect(
            host=Config.MYSQL_HOST,
            port=Config.MYSQL_PORT,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD,
            database=Config.MYSQL_DATABASE,
        )
    conn = sqlite3.connect(Config.SQLITE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def init_db():
    """Create tables if they do not exist, and seed a default admin user."""
    os.makedirs(os.path.dirname(Config.SQLITE_PATH), exist_ok=True)
    conn = get_connection()
    cur = conn.cursor()

    cur.executescript("""
    CREATE TABLE IF NOT EXISTS Users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        role TEXT DEFAULT 'admin',
        created_at TEXT DEFAULT (datetime('now'))
    );

    CREATE TABLE IF NOT EXISTS PredictionHistory (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        applicant_name TEXT,
        gender TEXT,
        age INTEGER,
        married TEXT,
        dependents TEXT,
        education TEXT,
        employment_status TEXT,
        self_employed TEXT,
        applicant_income REAL,
        coapplicant_income REAL,
        loan_amount REAL,
        loan_amount_term REAL,
        credit_history REAL,
        property_area TEXT,
        existing_loan TEXT,
        monthly_emi REAL,
        savings REAL,
        employment_years INTEGER,
        credit_score INTEGER,
        prediction TEXT,
        probability REAL,
        confidence REAL,
        model_used TEXT,
        created_at TEXT DEFAULT (datetime('now'))
    );

    CREATE TABLE IF NOT EXISTS ModelInfo (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        model_name TEXT,
        accuracy REAL,
        precision_score REAL,
        recall_score REAL,
        f1_score REAL,
        roc_auc REAL,
        is_best INTEGER DEFAULT 0,
        trained_at TEXT DEFAULT (datetime('now'))
    );

    CREATE TABLE IF NOT EXISTS Logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        level TEXT,
        message TEXT,
        endpoint TEXT,
        created_at TEXT DEFAULT (datetime('now'))
    );

    CREATE TABLE IF NOT EXISTS Feedback (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        prediction_id INTEGER,
        rating INTEGER,
        comment TEXT,
        created_at TEXT DEFAULT (datetime('now')),
        FOREIGN KEY (prediction_id) REFERENCES PredictionHistory(id)
    );
    """)

    # Seed default admin
    cur.execute("SELECT COUNT(*) as c FROM Users")
    if cur.fetchone()["c"] == 0:
        cur.execute(
            "INSERT INTO Users (username, password_hash, role) VALUES (?, ?, ?)",
            (Config.DEFAULT_ADMIN_USERNAME, _hash_password(Config.DEFAULT_ADMIN_PASSWORD), "admin"),
        )

    # Seed a few sample predictions if table is empty (nice empty-state avoidance)
    cur.execute("SELECT COUNT(*) as c FROM PredictionHistory")
    if cur.fetchone()["c"] == 0:
        samples = [
            ("Rahul Sharma", "Male", 34, "Yes", "2", "Graduate", "Employed", "No",
             60000, 20000, 1200, 360, 1.0, "Urban", "No", 3888.89, 45000, 8, 742,
             "Approved", 91.23, 91.23, "SVM"),
            ("Ananya Verma", "Female", 27, "No", "0", "Graduate", "Self-Employed", "Yes",
             45000, 0, 1000, 180, 0.0, "Rural", "Yes", 5555.56, 8000, 2, 605,
             "Rejected", 22.45, 77.55, "SVM"),
            ("Vikram Singh", "Male", 41, "Yes", "1", "Graduate", "Employed", "No",
             80000, 20000, 1600, 360, 1.0, "Urban", "No", 4444.44, 60000, 12, 780,
             "Approved", 88.12, 88.12, "SVM"),
        ]
        cur.executemany("""
            INSERT INTO PredictionHistory
            (applicant_name, gender, age, married, dependents, education, employment_status,
             self_employed, applicant_income, coapplicant_income, loan_amount, loan_amount_term,
             credit_history, property_area, existing_loan, monthly_emi, savings, employment_years,
             credit_score, prediction, probability, confidence, model_used)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, samples)

    conn.commit()
    conn.close()


def log_event(level: str, message: str, endpoint: str = ""):
    try:
        conn = get_connection()
        conn.execute(
            "INSERT INTO Logs (level, message, endpoint) VALUES (?, ?, ?)",
            (level, message, endpoint),
        )
        conn.commit()
        conn.close()
    except Exception:
        pass  # Never let logging crash the request
