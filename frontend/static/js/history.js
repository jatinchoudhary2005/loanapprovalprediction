// history.js

let currentPage = 1;
const perPage = 10;

async function loadHistory() {
  const search = document.getElementById("searchInput").value.trim();
  const status = document.getElementById("statusFilter").value;

  const params = new URLSearchParams({ page: currentPage, per_page: perPage });
  if (search) params.set("search", search);
  if (status) params.set("status", status);

  const { ok, data } = await apiRequest(`/history?${params.toString()}`);
  if (!ok) {
    showToast("Failed to load history.", "error");
    return;
  }
  renderTable(data.data);
  renderPagination(data.pagination);
}

function renderTable(rows) {
  const tbody = document.getElementById("historyTableBody");
  if (!rows.length) {
    tbody.innerHTML = `<tr><td colspan="8" class="text-center py-4 lp-muted">No prediction records found.</td></tr>`;
    return;
  }
  tbody.innerHTML = rows.map((r, i) => `
    <tr>
      <td class="px-3">${r.id}</td>
      <td>${r.applicant_name || "-"}</td>
      <td>${formatCurrency(r.applicant_income)}</td>
      <td>${formatCurrency((r.loan_amount || 0) * 1000)}</td>
      <td><span class="${r.prediction === 'Approved' ? 'badge-approved' : 'badge-rejected'}">${r.prediction}</span></td>
      <td>${r.probability}%</td>
      <td>${formatDate(r.created_at)}</td>
      <td><button class="btn btn-sm btn-outline-danger" onclick="deleteRecord(${r.id})">Delete</button></td>
    </tr>
  `).join("");
}

function renderPagination(p) {
  document.getElementById("paginationInfo").textContent =
    `Showing page ${p.page} of ${p.total_pages} (${p.total} total records)`;

  const controls = document.getElementById("paginationControls");
  let html = "";
  html += `<li class="page-item ${p.page <= 1 ? "disabled" : ""}"><a class="page-link" href="#" onclick="changePage(${p.page - 1});return false;">Prev</a></li>`;
  for (let i = 1; i <= p.total_pages; i++) {
    html += `<li class="page-item ${i === p.page ? "active" : ""}"><a class="page-link" href="#" onclick="changePage(${i});return false;">${i}</a></li>`;
  }
  html += `<li class="page-item ${p.page >= p.total_pages ? "disabled" : ""}"><a class="page-link" href="#" onclick="changePage(${p.page + 1});return false;">Next</a></li>`;
  controls.innerHTML = html;
}

function changePage(page) {
  currentPage = page;
  loadHistory();
}

async function deleteRecord(id) {
  if (!confirm("Delete this prediction record?")) return;
  const { ok, data } = await apiRequest(`/history/${id}`, { method: "DELETE" });
  if (ok) {
    showToast("Record deleted.", "success");
    loadHistory();
  } else {
    showToast(data.message || "Failed to delete record.", "error");
  }
}

document.getElementById("clearHistoryBtn").addEventListener("click", async () => {
  if (!confirm("This will permanently delete ALL prediction history. Continue?")) return;
  const { ok, data } = await apiRequest("/history", { method: "DELETE" });
  if (ok) {
    showToast("All history cleared.", "success");
    currentPage = 1;
    loadHistory();
  } else {
    showToast(data.message || "Failed to clear history.", "error");
  }
});

document.getElementById("exportCsvBtn").addEventListener("click", () => {
  window.location.href = "/api/history/export";
});

document.getElementById("applyFilterBtn").addEventListener("click", () => {
  currentPage = 1;
  loadHistory();
});
document.getElementById("searchInput").addEventListener("keyup", (e) => {
  if (e.key === "Enter") { currentPage = 1; loadHistory(); }
});

loadHistory();
