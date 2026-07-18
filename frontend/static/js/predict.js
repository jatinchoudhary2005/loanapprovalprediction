// predict.js

const loanForm = document.getElementById("loanForm");
const loadingBox = document.getElementById("loadingBox");
const resultPanel = document.getElementById("resultPanel");
const predictBtn = document.getElementById("predictBtn");

// Auto-calculate EMI as a helpful preview (still editable/overridable by user)
function autoCalcEmi() {
  const loanAmount = parseFloat(loanForm.loan_amount.value || 0);
  const term = parseFloat(loanForm.loan_amount_term.value || 360);
  if (loanAmount > 0 && term > 0 && !loanForm.monthly_emi.dataset.userEdited) {
    loanForm.monthly_emi.value = Math.round((loanAmount * 1000 / term) * 100) / 100;
  }
}
loanForm.loan_amount.addEventListener("input", autoCalcEmi);
loanForm.loan_amount_term.addEventListener("change", autoCalcEmi);
loanForm.monthly_emi.addEventListener("input", () => { loanForm.monthly_emi.dataset.userEdited = "true"; });

function validateForm() {
  let valid = true;
  const required = loanForm.querySelectorAll("[required]");
  required.forEach((field) => {
    field.classList.remove("field-invalid");
    if (!field.value || (field.type === "number" && Number(field.value) < 0)) {
      field.classList.add("field-invalid");
      valid = false;
    }
  });
  const income = parseFloat(loanForm.applicant_income.value || 0);
  if (income <= 0) {
    loanForm.applicant_income.classList.add("field-invalid");
    valid = false;
  }
  const loanAmt = parseFloat(loanForm.loan_amount.value || 0);
  if (loanAmt <= 0) {
    loanForm.loan_amount.classList.add("field-invalid");
    valid = false;
  }
  return valid;
}

loanForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  if (!validateForm()) {
    showToast("Please fill all required fields correctly.", "error");
    return;
  }

  const formData = new FormData(loanForm);
  const payload = Object.fromEntries(formData.entries());

  loanForm.classList.add("d-none");
  resultPanel.classList.add("d-none");
  loadingBox.classList.remove("d-none");
  predictBtn.disabled = true;

  try {
    const { ok, data } = await apiRequest("/predict", {
      method: "POST",
      body: JSON.stringify(payload),
    });

    loadingBox.classList.add("d-none");

    if (!ok || !data.success) {
      loanForm.classList.remove("d-none");
      showToast(data.message || "Prediction failed. Please check your inputs.", "error");
      return;
    }

    renderResult(data.data, payload);
    showToast("Prediction generated successfully!", "success");
  } catch (err) {
    loadingBox.classList.add("d-none");
    loanForm.classList.remove("d-none");
    showToast("Network error. Please try again.", "error");
  } finally {
    predictBtn.disabled = false;
  }
});

function renderResult(result, payload) {
  resultPanel.classList.remove("d-none");
  resultPanel.scrollIntoView({ behavior: "smooth", block: "start" });

  const approved = result.prediction === "Approved";
  const iconCircle = document.getElementById("resultIconCircle");
  iconCircle.className = "result-icon-circle " + (approved ? "result-approved" : "result-rejected");
  iconCircle.textContent = approved ? "✓" : "✕";

  const statusText = document.getElementById("resultStatusText");
  statusText.textContent = approved ? "Loan Approved!" : "Loan Rejected";
  statusText.style.color = approved ? "#16803c" : "#b91c1c";

  document.getElementById("resultProbability").textContent = result.approval_probability + "%";
  const bar = document.getElementById("resultProbabilityBar");
  bar.style.width = result.approval_probability + "%";
  bar.style.background = approved ? "var(--lp-green)" : "var(--lp-red)";

  const summary = document.getElementById("applicantSummary");
  const s = result.applicant_summary || {};
  summary.innerHTML = `
    <div class="d-flex justify-content-between py-1"><span class="lp-muted">Applicant Income:</span><span class="fw-semibold">${formatCurrency(s.applicant_income)}</span></div>
    <div class="d-flex justify-content-between py-1"><span class="lp-muted">Coapplicant Income:</span><span class="fw-semibold">${formatCurrency(s.coapplicant_income)}</span></div>
    <div class="d-flex justify-content-between py-1"><span class="lp-muted">Loan Amount:</span><span class="fw-semibold">${formatCurrency((s.loan_amount||0)*1000)}</span></div>
    <div class="d-flex justify-content-between py-1"><span class="lp-muted">Loan Term:</span><span class="fw-semibold">${s.loan_term} months</span></div>
    <div class="d-flex justify-content-between py-1"><span class="lp-muted">Credit History:</span><span class="fw-semibold">${s.credit_history == 1 ? "Good (1)" : "Bad (0)"}</span></div>
    <div class="d-flex justify-content-between py-1"><span class="lp-muted">Education:</span><span class="fw-semibold">${s.education}</span></div>
    <div class="d-flex justify-content-between py-1"><span class="lp-muted">Married:</span><span class="fw-semibold">${s.married}</span></div>
    <div class="d-flex justify-content-between py-1"><span class="lp-muted">Dependents:</span><span class="fw-semibold">${s.dependents}</span></div>
    <div class="d-flex justify-content-between py-1"><span class="lp-muted">Self Employed:</span><span class="fw-semibold">${s.self_employed}</span></div>
    <div class="d-flex justify-content-between py-1"><span class="lp-muted">Property Area:</span><span class="fw-semibold">${s.property_area}</span></div>
  `;

  const reasonsList = document.getElementById("reasonsList");
  reasonsList.innerHTML = (result.reasons || []).map(r => `<li class="mb-2">${r}</li>`).join("");

  document.getElementById("recommendationText").textContent = result.recommendation || "";
}

document.getElementById("tryAgainBtn").addEventListener("click", () => {
  resultPanel.classList.add("d-none");
  loanForm.classList.remove("d-none");
  loanForm.reset();
  delete loanForm.monthly_emi.dataset.userEdited;
  window.scrollTo({ top: 0, behavior: "smooth" });
});
