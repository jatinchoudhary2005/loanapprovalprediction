# 🏦 Loan Approval Prediction System

An end-to-end Machine Learning web application that predicts whether a loan
application is likely to be **Approved** or **Rejected**, based on applicant
financial and demographic information — complete with probability scores,
confidence meters, an analytics dashboard, prediction history, and an admin
panel.

Built to the accompanying PRD (`Product Requirements Document.pdf`) using
Python, Flask, and Scikit-Learn on the backend, with a responsive
Bootstrap-based frontend.

> **A note on tech stack:** the "master generation prompt" that accompanied
> the PRD requested a React/Vite/Tailwind frontend. The PRD itself (the
> source of truth for *what* to build) specifies **HTML, CSS, JavaScript,
> Bootstrap** as the frontend stack. This project follows the PRD, which
> keeps the whole app dependency-light and runnable with zero JS build step
> (no `npm install` required for the site itself — only Python). If you'd
> like a React rewrite of the same APIs, the REST endpoints documented below
> are already frontend-agnostic and ready to be consumed by one.

---

## ✨ Features

- **Loan Prediction** — instant Approved/Rejected decision with probability & confidence score
- **Explainable Results** — top influencing features + plain-language reasons behind each prediction
- **Prediction History** — search, filter, paginate, delete, export to CSV
- **Analytics Dashboard** — approval/rejection rates, income & loan distributions, EDA charts, model comparison
- **Admin Panel** — login-protected view of model statistics, dataset statistics, and history management
- **7 ML Algorithms Compared** — Logistic Regression, Decision Tree, Random Forest, SVM, KNN, Naive Bayes, Gradient Boosting — best one auto-selected and deployed
- **Dark Mode**, responsive design (desktop / tablet / mobile), toast notifications, loading states, input validation

---

## 📸 Pages

| Page | Route | Description |
|---|---|---|
| Landing | `/` | Overview, live model accuracy, workflow |
| Prediction Form | `/predict` | Loan application form → live prediction |
| Dashboard | `/dashboard` | EDA charts, model comparison, recent predictions |
| History | `/history` | Full prediction history with search/filter/export |
| About | `/about` | Tech stack, ML workflow, dataset & developer info |
| Admin Login | `/admin/login` | Admin authentication |
| Admin Dashboard | `/admin` | Model stats, dataset stats, history management |
| 404 | any unmatched route | Friendly not-found page |

---

## 🗂 Folder Structure

```
LoanApprovalPrediction/
├── dataset/
│   ├── generate_dataset.py     # Synthetic dataset generator
│   └── loan_data.csv           # Generated training dataset (3000 rows)
├── training/
│   └── train.py                # Full ML pipeline: preprocess → train → evaluate → save
├── models/                     # Saved artifacts (created by train.py)
│   ├── best_model.pkl
│   ├── scaler.pkl
│   ├── encoders.pkl
│   ├── feature_columns.pkl
│   ├── scale_columns.pkl
│   └── metrics.json
├── reports/
│   └── model_report.json       # Copy of evaluation metrics for reporting
├── charts/                     # PNG charts generated during training (EDA, ROC, confusion matrix...)
├── backend/
│   ├── app.py                  # Flask application entry point
│   ├── config.py                # Configuration (env-driven)
│   ├── database.py             # SQLite schema, seed data, logging
│   ├── routes/
│   │   ├── predict_routes.py
│   │   ├── history_routes.py
│   │   ├── dashboard_routes.py
│   │   └── auth_routes.py
│   └── utils/
│       ├── predictor.py        # Loads model artifacts and runs predictions
│       └── auth.py             # Token-based admin auth
├── frontend/
│   ├── templates/              # Jinja2 HTML pages (server-rendered)
│   └── static/
│       ├── css/style.css
│       └── js/                 # main.js, predict.js, dashboard.js, history.js, admin.js
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## 🚀 Installation & Running

### Prerequisites
- Python 3.10+
- pip

### 1. Backend setup

```bash
cd LoanApprovalPrediction

# (Recommended) create a virtual environment
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

pip install -r requirements.txt

# Copy environment template
cp .env.example .env
```

### 2. Train the model

The dataset is already generated and the model is already trained and
committed under `dataset/` and `models/`, so the app runs immediately without
this step. To regenerate everything from scratch:

```bash
python dataset/generate_dataset.py   # regenerate the synthetic dataset
python training/train.py             # retrain all 7 models, save the best one
```

This prints an accuracy/precision/recall/F1/AUC comparison table for every
model, saves the best model + preprocessing artifacts to `models/`, and
writes charts to `charts/`.

### 3. Run the backend

```bash
python backend/app.py
```

The app starts at **http://localhost:5000** — this single Flask server
serves both the REST API (`/api/...`) and the web pages (`/`, `/predict`,
`/dashboard`, etc.), so there is nothing else to start.

### 4. Log in to the admin panel

Go to `http://localhost:5000/admin/login`

```
Username: admin
Password: admin123
```

(Change these via `ADMIN_USERNAME` / `ADMIN_PASSWORD` in `.env` before first
run — they're seeded into the database on first launch.)

---

## 🔌 API Documentation

Base URL: `http://localhost:5000/api`

### `POST /predict`
Runs a prediction and saves it to history.

**Body:**
```json
{
  "applicant_name": "Rahul Sharma",
  "gender": "Male",
  "age": 34,
  "married": "Yes",
  "dependents": "2",
  "education": "Graduate",
  "employment_status": "Employed",
  "self_employed": "No",
  "applicant_income": 6000,
  "coapplicant_income": 2000,
  "loan_amount": 120,
  "loan_amount_term": 360,
  "credit_history": 1,
  "property_area": "Urban",
  "existing_loan": "No",
  "monthly_emi": 0,
  "savings": 5000,
  "employment_years": 5,
  "credit_score": 720
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "id": 4,
    "prediction": "Approved",
    "approval_probability": 91.23,
    "confidence_score": 91.23,
    "reasons": ["Positive credit history strongly supports approval", "..."],
    "top_influencing_features": [{"feature": "Credit_History", "importance": 0.287}, "..."],
    "recommendation": "Applicant meets the model's approval criteria...",
    "model_used": "SVM",
    "applicant_summary": { "...": "..." }
  }
}
```

### `POST /login`
Admin login. Body: `{ "username": "admin", "password": "admin123" }`.
Returns a bearer token to use in `Authorization: Bearer <token>` for
admin-only calls.

### `GET /history?search=&status=&page=1&per_page=10`
Paginated, searchable, filterable prediction history.

### `DELETE /history/<id>`
Deletes a single prediction record.

### `DELETE /history`
Clears all prediction history.

### `GET /history/export`
Downloads all history as CSV.

### `GET /dashboard`
Aggregated stats: totals, approval/rejection %, averages, most common
property area/education, recent predictions, daily trend.

### `GET /statistics`
EDA-style statistics computed directly from the training dataset
(distributions, income/loan stats).

### `GET /model-info`
Full model comparison (accuracy/precision/recall/F1/ROC-AUC/confusion
matrix per algorithm) and feature importances of the best model.

### `GET /health`
Simple health check.

---

## 🧠 Dataset

`dataset/loan_data.csv` is a **synthetically generated** dataset (3,000 rows)
modeled on the structure of the classic Kaggle/Analytics-Vidhya "Loan
Prediction" dataset — the same fields referenced in the PRD (applicant/
co-applicant income, loan amount & term, credit history, education,
property area, dependents, etc.), extended with the additional fields the
PRD calls for (existing loan, monthly EMI, savings, employment years,
credit score).

Approval labels are generated from a rule-based logistic model (credit
history, income, EMI burden, education, property area, etc. all contribute)
plus random noise, so the resulting classification task is realistic —
neither trivially separable nor unlearnable. Run
`python dataset/generate_dataset.py` to regenerate it (a new random seed can
be set inside the script).

> To use this project with a real-world dataset instead, simply replace
> `dataset/loan_data.csv` with your own file using the same column names
> (see the top of `training/train.py`) and re-run `training/train.py`.

---

## 🔬 Machine Learning Workflow

1. **Load Dataset** — `pandas.read_csv`
2. **Handle Missing Values** — mode/median imputation
3. **Feature Engineering** — Total Income, Income per Dependent, Loan-to-Income
   Ratio, EMI Ratio, Employment Stability Score, Savings Ratio, Credit
   Utilization
4. **Encode Categorical Variables** — Label Encoding
5. **Normalize Numerical Features** — `StandardScaler`
6. **Train/Test Split** — 80/20, stratified
7. **Train 7 Models** — Logistic Regression, Decision Tree, Random Forest,
   SVM, KNN, Naive Bayes, Gradient Boosting
8. **Evaluate** — Accuracy, Precision, Recall, F1, ROC-AUC, 5-fold
   Cross-Validation, Confusion Matrix, Classification Report
9. **Auto-select & Save Best Model** — highest test-set accuracy, saved via
   `joblib` alongside its scaler/encoders so the API can reproduce
   preprocessing exactly at inference time
10. **Deploy** — `backend/utils/predictor.py` loads the saved artifacts and
    serves predictions through `POST /api/predict`

Typical results on the bundled dataset (your numbers may vary slightly by
random seed):

| Model | Accuracy |
|---|---|
| Logistic Regression | ~74–82% |
| Decision Tree | ~74–79% |
| Random Forest | ~74–87% |
| SVM | ~76–85% |
| KNN | ~71–75% |
| Naive Bayes | ~73–79% |
| Gradient Boosting | ~75–80% |

The best-performing model on each training run is automatically selected
and deployed — check `models/metrics.json` or the `/admin` panel to see
which one is currently live.

---

## 🗄 Database

Uses **SQLite** by default (zero setup, file at `backend/database.db`,
auto-created and seeded on first run). Tables: `Users`, `PredictionHistory`,
`ModelInfo`, `Logs`, `Feedback`.

### Switching to MySQL
1. `pip install mysql-connector-python`
2. In `.env`, set `DB_TYPE=mysql` and fill in `MYSQL_HOST` / `MYSQL_PORT` /
   `MYSQL_USER` / `MYSQL_PASSWORD` / `MYSQL_DATABASE`
3. Create the database (`CREATE DATABASE loan_approval_db;`) — the app will
   create the tables on first run, same as SQLite.

---

## 🚢 Deployment Guide (brief)

- **WSGI server:** don't use `python app.py`'s dev server in production —
  run with `gunicorn -w 4 -b 0.0.0.0:5000 backend.app:app` (add
  `gunicorn` to `requirements.txt`).
- **Reverse proxy:** put Nginx or a platform load balancer in front for TLS
  and static file caching.
- **Environment variables:** set `FLASK_DEBUG=False`, strong `SECRET_KEY` /
  `JWT_SECRET_KEY`, and real admin credentials in production `.env`.
- **Database:** for multi-instance deployments, switch to MySQL (see
  above) since SQLite is file-based and not safe for concurrent writers
  across multiple processes/servers.
- **Static assets:** `frontend/static` can be served directly by Nginx/CDN
  in production for better performance.
- **Containers:** a straightforward `Dockerfile` would `pip install -r
  requirements.txt` then `CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000",
  "backend.app:app"]` — left out here to keep the deliverable dependency-free,
  but trivial to add.

---

## 🔮 Future Enhancements

(as identified in the PRD)

- Full JWT-based auth with refresh tokens & role-based access control
- Deep Learning model option
- SHAP-based explainability (richer than the current feature-importance +
  rule-based reasons)
- Live bank API integration
- PDF report generation & email delivery of prediction reports
- SMS notifications
- Docker support & CI/CD pipeline
- Scheduled model retraining
- Multi-language support, voice input

---

## 🧾 License

This project is provided for educational and portfolio purposes.

---

## 👤 Developer

**Jatin Choudhary** — Loan Approval Prediction | Python, Flask, Scikit-Learn

Developed an end-to-end Machine Learning web application for predicting
loan approval based on applicant financial and demographic information.
Performed data preprocessing, feature engineering, exploratory data
analysis (EDA), model training, evaluation, and deployment. Implemented
multiple classification algorithms including Logistic Regression, Decision
Tree, Random Forest, and SVM, selecting the best-performing model using
evaluation metrics. Built a responsive Flask-based web application with
prediction history, probability scoring, interactive dashboards, and REST
APIs for real-time loan approval predictions.
