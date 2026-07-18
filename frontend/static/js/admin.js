// admin.js

(function guardAdmin() {
  const token = localStorage.getItem("lp-admin-token");
  if (!token) {
    window.location.href = "/admin/login";
  }
})();

document.getElementById("logoutBtn").addEventListener("click", () => {
  localStorage.removeItem("lp-admin-token");
  window.location.href = "/admin/login";
});

async function loadAdminData() {
  const [dashRes, modelRes, statsRes, historyRes] = await Promise.all([
    apiRequest("/dashboard"),
    apiRequest("/model-info"),
    apiRequest("/statistics"),
    apiRequest("/history?per_page=15"),
  ]);

  if (dashRes.ok) {
    const d = dashRes.data.data;
    document.getElementById("aTotal").textContent = d.total_predictions;
    document.getElementById("aApproved").textContent = d.approved;
    document.getElementById("aRejected").textContent = d.rejected;
  }

  if (modelRes.ok) {
    const m = modelRes.data.data;
    document.getElementById("aBestModel").textContent = m.best_model;
    const tbody = document.querySelector("#modelStatsTable tbody");
    tbody.innerHTML = Object.entries(m.models).map(([name, s]) => `
      <tr class="${name === m.best_model ? 'fw-semibold' : ''}">
        <td class="px-3">${name} ${name === m.best_model ? '⭐' : ''}</td>
        <td>${(s.accuracy * 100).toFixed(2)}%</td>
        <td>${(s.precision * 100).toFixed(2)}%</td>
        <td>${(s.recall * 100).toFixed(2)}%</td>
        <td>${(s.f1_score * 100).toFixed(2)}%</td>
        <td>${s.roc_auc ? (s.roc_auc * 100).toFixed(2) + "%" : "-"}</td>
      </tr>
    `).join("");
  }

  if (statsRes.ok) {
    const s = statsRes.data.data;
    document.getElementById("datasetStats").innerHTML = `
      <div class="row g-3">
        <div class="col-md-3"><strong>Dataset Size:</strong> ${s.dataset_size} records</div>
        <div class="col-md-3"><strong>Avg Income:</strong> ${formatCurrency(s.income_stats.mean)}</div>
        <div class="col-md-3"><strong>Avg Loan Amount:</strong> ${formatCurrency(s.loan_amount_stats.mean * 1000)}</div>
        <div class="col-md-3"><strong>Max Loan Amount:</strong> ${formatCurrency(s.loan_amount_stats.max * 1000)}</div>
      </div>`;
  }

  if (historyRes.ok) {
    const rows = historyRes.data.data;
    const tbody = document.getElementById("adminHistoryBody");
    tbody.innerHTML = rows.length ? rows.map(r => `
      <tr>
        <td class="px-3">${r.id}</td>
        <td>${r.applicant_name || "-"}</td>
        <td><span class="${r.prediction === 'Approved' ? 'badge-approved' : 'badge-rejected'}">${r.prediction}</span></td>
        <td>${r.probability}%</td>
        <td>${formatDate(r.created_at)}</td>
        <td><button class="btn btn-sm btn-outline-danger" onclick="adminDelete(${r.id})">Delete</button></td>
      </tr>
    `).join("") : `<tr><td colspan="6" class="text-center py-4 lp-muted">No records found.</td></tr>`;
  }
}

async function adminDelete(id) {
  if (!confirm("Delete this record?")) return;
  const { ok } = await apiRequest(`/history/${id}`, { method: "DELETE" });
  if (ok) { showToast("Deleted.", "success"); loadAdminData(); }
}

document.getElementById("adminClearBtn").addEventListener("click", async () => {
  if (!confirm("This will permanently delete ALL prediction history. Continue?")) return;
  const { ok } = await apiRequest("/history", { method: "DELETE" });
  if (ok) { showToast("All history cleared.", "success"); loadAdminData(); }
});

loadAdminData();
