"""
generate_dataset.py
--------------------
Generates a realistic synthetic loan-approval dataset (loan_data.csv)
based on common Loan Prediction datasets (Analytics Vidhya style),
with clear underlying rules so trained models achieve realistic accuracy
(80-87%) as targeted in the PRD.

Run:  python generate_dataset.py
"""

import numpy as np
import pandas as pd
import os

np.random.seed(42)

N = 3000

genders = np.random.choice(["Male", "Female"], size=N, p=[0.78, 0.22])
married = np.random.choice(["Yes", "No"], size=N, p=[0.65, 0.35])
dependents = np.random.choice(["0", "1", "2", "3+"], size=N, p=[0.55, 0.18, 0.17, 0.10])
education = np.random.choice(["Graduate", "Not Graduate"], size=N, p=[0.78, 0.22])
self_employed = np.random.choice(["Yes", "No"], size=N, p=[0.14, 0.86])
property_area = np.random.choice(["Urban", "Semiurban", "Rural"], size=N, p=[0.38, 0.38, 0.24])
credit_history = np.random.choice([1.0, 0.0], size=N, p=[0.84, 0.16])

applicant_income = np.round(np.random.gamma(shape=3.2, scale=1800, size=N) + 1500)
coapplicant_income = np.round(
    np.where(married == "Yes",
             np.random.gamma(shape=2.0, scale=900, size=N),
             0)
)
loan_amount = np.round(
    (applicant_income + coapplicant_income) * np.random.uniform(0.08, 0.22, size=N) / 10
) * 10
loan_amount = np.clip(loan_amount, 10, 700)

loan_term = np.random.choice([120, 180, 240, 300, 360, 480], size=N,
                              p=[0.05, 0.08, 0.10, 0.12, 0.55, 0.10])

age = np.random.randint(21, 65, size=N)
employment_status = np.random.choice(["Employed", "Self-Employed", "Unemployed"], size=N,
                                      p=[0.72, 0.20, 0.08])
existing_loan = np.random.choice(["Yes", "No"], size=N, p=[0.30, 0.70])
employment_years = np.clip(np.round(np.random.exponential(scale=5, size=N)), 0, 35).astype(int)
total_income = applicant_income + coapplicant_income
monthly_emi = np.round((loan_amount * 1000) / loan_term, 2)
savings = np.round(np.random.gamma(shape=2.0, scale=1500, size=N))
credit_score = np.clip(np.round(np.random.normal(680, 70, size=N)), 300, 900).astype(int)

# ----- Rule-based probability of approval (adds realistic signal/noise) -----
dep_num = np.array([3 if d == "3+" else int(d) for d in dependents])
emi_ratio = monthly_emi / (total_income / 12 + 1)

logit = (
    2.6 * credit_history
    + 0.00035 * total_income
    - 0.006 * loan_amount
    - 0.35 * emi_ratio
    + 0.35 * (education == "Graduate")
    + 0.20 * (property_area == "Semiurban")
    - 0.15 * (property_area == "Rural")
    - 0.12 * dep_num
    - 0.4 * (employment_status == "Unemployed")
    - 0.25 * (existing_loan == "Yes")
    + 0.08 * employment_years
    + 0.0015 * credit_score
    - 0.9
)

prob = 1 / (1 + np.exp(-logit))
noise = np.random.normal(0, 0.35, size=N)
final_prob = np.clip(prob + noise, 0, 1)
loan_status = np.where(final_prob > 0.5, "Y", "N")

df = pd.DataFrame({
    "Applicant_Name": [f"Applicant_{i+1}" for i in range(N)],
    "Gender": genders,
    "Age": age,
    "Married": married,
    "Dependents": dependents,
    "Education": education,
    "Employment_Status": employment_status,
    "Self_Employed": self_employed,
    "ApplicantIncome": applicant_income.astype(int),
    "CoapplicantIncome": coapplicant_income.astype(int),
    "LoanAmount": loan_amount.astype(int),
    "Loan_Amount_Term": loan_term,
    "Credit_History": credit_history,
    "Property_Area": property_area,
    "Existing_Loan": existing_loan,
    "Monthly_EMI": monthly_emi,
    "Savings": savings.astype(int),
    "Employment_Years": employment_years,
    "Credit_Score": credit_score,
    "Loan_Status": loan_status,
})

# Inject a few missing values to mimic the real Loan Prediction dataset
for col in ["Gender", "Married", "Dependents", "Self_Employed", "LoanAmount",
            "Loan_Amount_Term", "Credit_History"]:
    idx = np.random.choice(df.index, size=int(N * 0.02), replace=False)
    df.loc[idx, col] = np.nan

out_path = os.path.join(os.path.dirname(__file__), "loan_data.csv")
df.to_csv(out_path, index=False)
print(f"Dataset generated: {out_path}  ({len(df)} rows)")
print(df["Loan_Status"].value_counts(normalize=True))
