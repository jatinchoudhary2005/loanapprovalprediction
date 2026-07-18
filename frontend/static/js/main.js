// main.js - shared utilities across all pages

const API_BASE = "/api";

/* ---------------- Dark Mode ---------------- */
(function initDarkMode() {
  const saved = localStorage.getItem("lp-theme");
  if (saved === "dark") document.body.classList.add("dark-mode");
  document.addEventListener("DOMContentLoaded", () => {
    const btn = document.getElementById("darkModeToggle");
    if (!btn) return;
    btn.textContent = document.body.classList.contains("dark-mode") ? "☀️" : "🌙";
    btn.addEventListener("click", () => {
      document.body.classList.toggle("dark-mode");
      const isDark = document.body.classList.contains("dark-mode");
      localStorage.setItem("lp-theme", isDark ? "dark" : "light");
      btn.textContent = isDark ? "☀️" : "🌙";
    });
  });
})();

/* ---------------- Toast Notifications ---------------- */
function showToast(message, type = "success") {
  const container = document.getElementById("toastContainer");
  if (!container) return;
  const bg = type === "success" ? "text-bg-success" : type === "error" ? "text-bg-danger" : "text-bg-warning";
  const el = document.createElement("div");
  el.className = `toast align-items-center ${bg} border-0`;
  el.setAttribute("role", "alert");
  el.innerHTML = `
    <div class="d-flex">
      <div class="toast-body">${message}</div>
      <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
    </div>`;
  container.appendChild(el);
  const toast = new bootstrap.Toast(el, { delay: 3500 });
  toast.show();
  el.addEventListener("hidden.bs.toast", () => el.remove());
}

/* ---------------- API Helper ---------------- */
async function apiRequest(path, options = {}) {
  const headers = Object.assign({ "Content-Type": "application/json" }, options.headers || {});
  const token = localStorage.getItem("lp-admin-token");
  if (token && path.startsWith("/history") === false) {
    // attach token where relevant (admin endpoints check it server-side)
  }
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const res = await fetch(API_BASE + path, Object.assign({}, options, { headers }));
  let data;
  try {
    data = await res.json();
  } catch (e) {
    data = { success: false, message: "Unexpected server response." };
  }
  if (!res.ok && res.status !== 401) {
    // let callers handle message
  }
  return { status: res.status, ok: res.ok, data };
}

function formatCurrency(value) {
  if (value === null || value === undefined || isNaN(value)) return "₹0";
  return "₹" + Number(value).toLocaleString("en-IN");
}

function formatDate(isoStr) {
  if (!isoStr) return "-";
  try {
    const d = new Date(isoStr.replace(" ", "T") + "Z");
    return d.toLocaleString("en-IN", { day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });
  } catch (e) {
    return isoStr;
  }
}
