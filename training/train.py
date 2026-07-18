"""
train.py
--------
Complete Machine Learning pipeline for the Loan Approval Prediction System.

Steps (per PRD section 10):
 1. Load Dataset
 2. Handle Missing Values
 3. Encode Categorical Variables
 4. Normalize Numerical Features
 5. Feature Engineering
 6. Split Dataset
 7. Train Models (Logistic Regression, Decision Tree, Random Forest, SVM, KNN, Naive Bayes, Gradient Boosting)
 8. Evaluate Models (Accuracy, Precision, Recall, F1, ROC-AUC, Confusion Matrix, CV)
 9. Save Best Model
10. Save encoders / scaler / feature importance / metrics / charts for the app to reuse

Run:  python train.py
"""

import os
import json
import warnings
import joblib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.svm import SVC
from sklearn.neighbors import KNeighborsClassifier
from sklearn.naive_bayes import GaussianNB
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, roc_curve, confusion_matrix, classification_report
)

warnings.filterwarnings("ignore")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATASET_PATH = os.path.join(BASE_DIR, "dataset", "loan_data.csv")
MODELS_DIR = os.path.join(BASE_DIR, "models")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")
CHARTS_DIR = os.path.join(BASE_DIR, "charts")

os.makedirs(MODELS_DIR, exist_ok=True)
os.makedirs(REPORTS_DIR, exist_ok=True)
os.makedirs(CHARTS_DIR, exist_ok=True)

CATEGORICAL_COLS = ["Gender", "Married", "Dependents", "Education", "Employment_Status",
                     "Self_Employed", "Property_Area", "Existing_Loan"]
NUMERIC_COLS = ["Age", "ApplicantIncome", "CoapplicantIncome", "LoanAmount",
                 "Loan_Amount_Term", "Credit_History", "Monthly_EMI", "Savings",
                 "Employment_Years", "Credit_Score"]
ENGINEERED_COLS = ["Total_Income", "Income_Per_Dependent", "Loan_To_Income_Ratio",
                    "EMI_Ratio", "Employment_Stability_Score", "Savings_Ratio",
                    "Credit_Utilization"]


def load_data():
    print("Step 1: Loading dataset...")
    df = pd.read_csv(DATASET_PATH)
    print(f"  Loaded {len(df)} rows, {len(df.columns)} columns")
    return df


def handle_missing_values(df):
    print("Step 2: Handling missing values...")
    for col in CATEGORICAL_COLS:
        if df[col].isnull().any():
            df[col] = df[col].fillna(df[col].mode()[0])
    for col in ["LoanAmount", "Loan_Amount_Term", "Credit_History"]:
        if df[col].isnull().any():
            df[col] = df[col].fillna(df[col].median())
    return df


def engineer_features(df):
    print("Step 5 (prep): Feature engineering...")
    dep_num = df["Dependents"].apply(lambda x: 3 if str(x) == "3+" else int(x))
    df["Total_Income"] = df["ApplicantIncome"] + df["CoapplicantIncome"]
    df["Income_Per_Dependent"] = df["Total_Income"] / (dep_num + 1)
    df["Loan_To_Income_Ratio"] = (df["LoanAmount"] * 1000) / (df["Total_Income"] + 1)
    df["EMI_Ratio"] = df["Monthly_EMI"] / ((df["Total_Income"] / 12) + 1)
    df["Employment_Stability_Score"] = df["Employment_Years"] / (df["Age"] - 18 + 1)
    df["Savings_Ratio"] = df["Savings"] / (df["Total_Income"] + 1)
    df["Credit_Utilization"] = 1 - (df["Credit_Score"] - 300) / 600
    return df


def encode_features(df):
    print("Step 3: Encoding categorical variables...")
    encoders = {}
    df_enc = df.copy()
    df_enc["Dependents"] = df_enc["Dependents"].apply(lambda x: 3 if str(x) == "3+" else int(x))
    label_cols = ["Gender", "Married", "Education", "Employment_Status",
                  "Self_Employed", "Property_Area", "Existing_Loan"]
    for col in label_cols:
        le = LabelEncoder()
        df_enc[col] = le.fit_transform(df_enc[col].astype(str))
        encoders[col] = le
    target_le = LabelEncoder()
    df_enc["Loan_Status"] = target_le.fit_transform(df_enc["Loan_Status"])  # N=0, Y=1
    encoders["Loan_Status"] = target_le
    return df_enc, encoders


FEATURE_COLUMNS = [
    "Gender", "Age", "Married", "Dependents", "Education", "Employment_Status",
    "Self_Employed", "ApplicantIncome", "CoapplicantIncome", "LoanAmount",
    "Loan_Amount_Term", "Credit_History", "Property_Area", "Existing_Loan",
    "Monthly_EMI", "Savings", "Employment_Years", "Credit_Score",
] + ENGINEERED_COLS


def build_models():
    return {
        "Logistic Regression": LogisticRegression(max_iter=1000, random_state=42),
        "Decision Tree": DecisionTreeClassifier(max_depth=6, random_state=42),
        "Random Forest": RandomForestClassifier(n_estimators=300, max_depth=10, random_state=42),
        "SVM": SVC(kernel="rbf", probability=True, random_state=42),
        "KNN": KNeighborsClassifier(n_neighbors=9),
        "Naive Bayes": GaussianNB(),
        "Gradient Boosting": GradientBoostingClassifier(n_estimators=200, max_depth=3, random_state=42),
    }


def evaluate_model(name, model, X_train, X_test, y_train, y_test):
    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, 1] if hasattr(model, "predict_proba") else None

    acc = accuracy_score(y_test, y_pred)
    prec = precision_score(y_test, y_pred, zero_division=0)
    rec = recall_score(y_test, y_pred, zero_division=0)
    f1 = f1_score(y_test, y_pred, zero_division=0)
    auc = roc_auc_score(y_test, y_proba) if y_proba is not None else None
    cv_scores = cross_val_score(model, X_train, y_train, cv=5, scoring="accuracy")
    cm = confusion_matrix(y_test, y_pred).tolist()
    report = classification_report(y_test, y_pred, output_dict=True)

    print(f"  {name:22s} | Acc: {acc*100:5.2f}%  Prec: {prec*100:5.2f}%  "
          f"Rec: {rec*100:5.2f}%  F1: {f1*100:5.2f}%  AUC: {(auc or 0)*100:5.2f}%")

    return {
        "model": model,
        "accuracy": acc,
        "precision": prec,
        "recall": rec,
        "f1_score": f1,
        "roc_auc": auc,
        "cv_mean": cv_scores.mean(),
        "cv_std": cv_scores.std(),
        "confusion_matrix": cm,
        "classification_report": report,
        "y_proba": y_proba,
    }


def plot_charts(df_raw, results, best_name, X_test, y_test):
    print("Generating charts...")

    # Loan status distribution
    plt.figure(figsize=(5, 4))
    df_raw["Loan_Status"].value_counts().plot(kind="bar", color=["#4f46e5", "#ef4444"])
    plt.title("Loan Approval Distribution")
    plt.xlabel("Status")
    plt.ylabel("Count")
    plt.tight_layout()
    plt.savefig(os.path.join(CHARTS_DIR, "loan_status_distribution.png"))
    plt.close()

    # Income distribution
    plt.figure(figsize=(5, 4))
    df_raw["ApplicantIncome"].plot(kind="hist", bins=30, color="#6366f1")
    plt.title("Applicant Income Distribution")
    plt.xlabel("Income")
    plt.tight_layout()
    plt.savefig(os.path.join(CHARTS_DIR, "income_distribution.png"))
    plt.close()

    # Model comparison bar chart
    plt.figure(figsize=(6, 4))
    names = list(results.keys())
    accs = [results[n]["accuracy"] * 100 for n in names]
    colors = ["#22c55e" if n == best_name else "#6366f1" for n in names]
    plt.barh(names, accs, color=colors)
    plt.xlabel("Accuracy (%)")
    plt.title("Model Comparison")
    plt.tight_layout()
    plt.savefig(os.path.join(CHARTS_DIR, "model_comparison.png"))
    plt.close()

    # ROC curve for best model
    best_proba = results[best_name]["y_proba"]
    if best_proba is not None:
        fpr, tpr, _ = roc_curve(y_test, best_proba)
        plt.figure(figsize=(5, 5))
        plt.plot(fpr, tpr, color="#4f46e5", label=f"AUC = {results[best_name]['roc_auc']:.3f}")
        plt.plot([0, 1], [0, 1], linestyle="--", color="gray")
        plt.xlabel("False Positive Rate")
        plt.ylabel("True Positive Rate")
        plt.title(f"ROC Curve - {best_name}")
        plt.legend()
        plt.tight_layout()
        plt.savefig(os.path.join(CHARTS_DIR, "roc_curve.png"))
        plt.close()

    # Confusion matrix heatmap for best model
    cm = np.array(results[best_name]["confusion_matrix"])
    plt.figure(figsize=(4.5, 4))
    plt.imshow(cm, cmap="Blues")
    plt.title(f"Confusion Matrix - {best_name}")
    plt.colorbar()
    plt.xticks([0, 1], ["Rejected", "Approved"])
    plt.yticks([0, 1], ["Rejected", "Approved"])
    for i in range(2):
        for j in range(2):
            plt.text(j, i, str(cm[i, j]), ha="center", va="center", color="black")
    plt.tight_layout()
    plt.savefig(os.path.join(CHARTS_DIR, "confusion_matrix.png"))
    plt.close()


def main():
    df = load_data()
    df = handle_missing_values(df)
    df = engineer_features(df)
    df_enc, encoders = encode_features(df)

    X = df_enc[FEATURE_COLUMNS]
    y = df_enc["Loan_Status"]

    print("Step 6: Splitting dataset (80/20)...")
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    print("Step 4: Normalizing numerical features...")
    scaler = StandardScaler()
    scale_cols = NUMERIC_COLS + ENGINEERED_COLS
    X_train_scaled = X_train.copy()
    X_test_scaled = X_test.copy()
    X_train_scaled[scale_cols] = scaler.fit_transform(X_train[scale_cols])
    X_test_scaled[scale_cols] = scaler.transform(X_test[scale_cols])

    print("Step 7 & 8: Training & evaluating models...")
    models = build_models()
    results = {}
    for name, model in models.items():
        results[name] = evaluate_model(name, model, X_train_scaled, X_test_scaled, y_train, y_test)

    best_name = max(results, key=lambda n: results[n]["accuracy"])
    best_model = results[best_name]["model"]
    print(f"\nStep 9: Best model -> {best_name} ({results[best_name]['accuracy']*100:.2f}% accuracy)")

    # Feature importance (from tree-based model if best is one, else Random Forest as reference)
    importance_source = best_model if hasattr(best_model, "feature_importances_") else results["Random Forest"]["model"]
    importances = getattr(importance_source, "feature_importances_", None)
    feature_importance = {}
    if importances is not None:
        pairs = sorted(zip(FEATURE_COLUMNS, importances), key=lambda x: -x[1])
        feature_importance = {k: float(v) for k, v in pairs}

    print("Step 10: Saving model, encoders, scaler, metrics...")
    joblib.dump(best_model, os.path.join(MODELS_DIR, "best_model.pkl"))
    joblib.dump(scaler, os.path.join(MODELS_DIR, "scaler.pkl"))
    joblib.dump(encoders, os.path.join(MODELS_DIR, "encoders.pkl"))
    joblib.dump(FEATURE_COLUMNS, os.path.join(MODELS_DIR, "feature_columns.pkl"))
    joblib.dump(scale_cols, os.path.join(MODELS_DIR, "scale_columns.pkl"))

    metrics_summary = {
        "best_model": best_name,
        "trained_at": pd.Timestamp.now().isoformat(),
        "dataset_size": len(df),
        "models": {
            name: {
                "accuracy": r["accuracy"],
                "precision": r["precision"],
                "recall": r["recall"],
                "f1_score": r["f1_score"],
                "roc_auc": r["roc_auc"],
                "cv_mean": r["cv_mean"],
                "cv_std": r["cv_std"],
                "confusion_matrix": r["confusion_matrix"],
            } for name, r in results.items()
        },
        "feature_importance": feature_importance,
    }
    with open(os.path.join(MODELS_DIR, "metrics.json"), "w") as f:
        json.dump(metrics_summary, f, indent=2)
    with open(os.path.join(REPORTS_DIR, "model_report.json"), "w") as f:
        json.dump(metrics_summary, f, indent=2)

    plot_charts(df, results, best_name, X_test_scaled, y_test)

    print("\n✅ Training complete. Artifacts saved to /models, /reports, /charts")


if __name__ == "__main__":
    main()
