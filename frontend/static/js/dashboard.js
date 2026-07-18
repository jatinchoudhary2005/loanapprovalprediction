// dashboard.js

const CHART_PALETTE = ["#4f46e5", "#22c55e", "#f59e0b", "#ef4444", "#0ea5e9", "#a855f7", "#14b8a6"];

Chart.defaults.font.family = "Inter, sans-serif";

function isDark() { return document.body.classList.contains("dark-mode"); }
function gridColor() { return isDark() ? "rgba(255,255,255,0.06)" : "rgba(0,0,0,0.06)"; }
function textColor() { return isDark() ? "#c9d2e3" : "#4b5563"; }

async function loadDashboard() {
  const [dashRes, statsRes, modelRes] = await Promise.all([
    apiRequest("/dashboard"),
    apiRequest("/statistics"),
    apiRequest("/model-info"),
  ]);

  if (dashRes.ok) renderStatCards(dashRes.data.data);
  if (statsRes.ok) renderEdaCharts(statsRes.data.data);
  if (modelRes.ok) renderModelCharts(modelRes.data.data);
  if (dashRes.ok) renderRecentTable(dashRes.data.data.recent_predictions);
}

function renderStatCards(d) {
  document.getElementById("dTotal").textContent = d.total_predictions;
  document.getElementById("dApprovalPct").textContent = d.approval_percentage + "%";
  document.getElementById("dRejectionPct").textContent = d.rejection_percentage + "%";
  document.getElementById("dAvgLoan").textContent = formatCurrency(d.average_loan_amount * 1000 || 0);
  document.getElementById("dAvgIncome").textContent = formatCurrency(d.average_income);
  document.getElementById("dCommonArea").textContent = d.most_common_property_area;
  document.getElementById("dCommonEdu").textContent = d.most_common_education;
}

function renderRecentTable(rows) {
  const tbody = document.getElementById("recentPredictionsBody");
  if (!rows || !rows.length) {
    tbody.innerHTML = `<tr><td colspan="6" class="text-center py-4 lp-muted">No predictions yet. <a href="/predict">Make one now</a>.</td></tr>`;
    return;
  }
  tbody.innerHTML = rows.map((r, i) => `
    <tr>
      <td class="px-3">${i + 1}</td>
      <td>${formatCurrency(r.applicant_income)}</td>
      <td>${formatCurrency((r.loan_amount || 0) * 1000)}</td>
      <td><span class="${r.prediction === 'Approved' ? 'badge-approved' : 'badge-rejected'}">${r.prediction}</span></td>
      <td>${r.probability}%</td>
      <td>${formatDate(r.created_at)}</td>
    </tr>
  `).join("");
}

function renderEdaCharts(stats) {
  new Chart(document.getElementById("chartLoanStatus"), {
    type: "doughnut",
    data: {
      labels: Object.keys(stats.loan_status_distribution).map(k => k === "Y" ? "Approved" : "Rejected"),
      datasets: [{ data: Object.values(stats.loan_status_distribution), backgroundColor: ["#4f46e5", "#ef4444"] }]
    },
    options: { plugins: { legend: { position: "bottom", labels: { color: textColor() } } } }
  });

  new Chart(document.getElementById("chartEducation"), {
    type: "pie",
    data: {
      labels: Object.keys(stats.education_distribution),
      datasets: [{ data: Object.values(stats.education_distribution), backgroundColor: CHART_PALETTE }]
    },
    options: { plugins: { legend: { position: "bottom", labels: { color: textColor() } } } }
  });

  new Chart(document.getElementById("chartProperty"), {
    type: "bar",
    data: {
      labels: Object.keys(stats.property_area_distribution),
      datasets: [{ label: "Applicants", data: Object.values(stats.property_area_distribution), backgroundColor: "#4f46e5", borderRadius: 6 }]
    },
    options: {
      plugins: { legend: { display: false } },
      scales: { x: { grid: { display: false }, ticks: { color: textColor() } }, y: { grid: { color: gridColor() }, ticks: { color: textColor() } } }
    }
  });

  new Chart(document.getElementById("chartIncome"), {
    type: "bar",
    data: {
      labels: ["Min", "Median", "Mean", "Max"],
      datasets: [{ label: "Applicant Income (₹)", data: [stats.income_stats.min, stats.income_stats.median, stats.income_stats.mean, stats.income_stats.max], backgroundColor: "#0ea5e9", borderRadius: 6 }]
    },
    options: {
      plugins: { legend: { display: false } },
      scales: { x: { grid: { display: false }, ticks: { color: textColor() } }, y: { grid: { color: gridColor() }, ticks: { color: textColor() } } }
    }
  });

  new Chart(document.getElementById("chartCredit"), {
    type: "doughnut",
    data: {
      labels: Object.keys(stats.credit_history_distribution).map(k => k === "1.0" || k === "1" ? "Good (1)" : "Bad (0)"),
      datasets: [{ data: Object.values(stats.credit_history_distribution), backgroundColor: ["#22c55e", "#ef4444"] }]
    },
    options: { plugins: { legend: { position: "bottom", labels: { color: textColor() } } } }
  });
}

function renderModelCharts(modelData) {
  const names = Object.keys(modelData.models);
  const accs = names.map(n => +(modelData.models[n].accuracy * 100).toFixed(2));
  const colors = names.map(n => n === modelData.best_model ? "#22c55e" : "#4f46e5");

  new Chart(document.getElementById("chartModelComparison"), {
    type: "bar",
    data: { labels: names, datasets: [{ label: "Accuracy (%)", data: accs, backgroundColor: colors, borderRadius: 6 }] },
    options: {
      indexAxis: "y",
      plugins: { legend: { display: false } },
      scales: { x: { grid: { color: gridColor() }, ticks: { color: textColor() }, suggestedMax: 100 }, y: { grid: { display: false }, ticks: { color: textColor() } } }
    }
  });

  const features = Object.entries(modelData.feature_importance || {}).slice(0, 8);
  new Chart(document.getElementById("chartFeatureImportance"), {
    type: "bar",
    data: {
      labels: features.map(f => f[0]),
      datasets: [{ label: "Importance", data: features.map(f => +f[1].toFixed(4)), backgroundColor: "#a855f7", borderRadius: 6 }]
    },
    options: {
      indexAxis: "y",
      plugins: { legend: { display: false } },
      scales: { x: { grid: { color: gridColor() }, ticks: { color: textColor() } }, y: { grid: { display: false }, ticks: { color: textColor() } } }
    }
  });

  document.getElementById("dBestModel").textContent = modelData.best_model;
  document.getElementById("bestModelBanner").textContent = `${modelData.best_model} (${(modelData.models[modelData.best_model].accuracy * 100).toFixed(2)}%)`;
}

loadDashboard();
