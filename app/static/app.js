// ── Helpers ─────────────────────────────────────────
const fmtBytes = (b) => {
  if (!b || b === 0) return "0 B";
  const u = ["B", "KB", "MB", "GB", "TB"];
  const i = Math.floor(Math.log(b) / Math.log(1024));
  return (b / Math.pow(1024, i)).toFixed(1) + " " + u[i];
};

const fmtDate = (d) => {
  const dt = new Date(d + (d.endsWith("Z") ? "" : "Z"));
  return dt.toLocaleDateString() + " " + dt.toLocaleTimeString();
};

const badgeClass = (status) => {
  const map = {
    active: "badge-active",
    queued: "badge-queued",
    completed: "badge-completed",
    failed: "badge-failed",
    cancelled: "badge-cancelled",
  };
  return map[status] || "";
};

// ── Download Queue ──────────────────────────────────
async function startDownload(inputId) {
  const el = document.getElementById(inputId);
  const repo = el.value.trim();
  if (!repo) return;

  const res = await fetch("/api/downloads", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ repo_id: repo }),
  });

  if (res.ok) {
    el.value = "";
    showToast(`Added ${repo} to queue`);
  } else {
    const data = await res.json();
    showToast(data.error || "Failed to add download", "error");
  }

  // Refresh page if on downloads page
  if (location.pathname === "/downloads") loadDownloads();
  if (location.pathname === "/") loadDashboard();
}

async function cancelDownload(id) {
  await fetch(`/api/downloads/${id}/cancel`, { method: "POST" });
  loadDownloads();
}

async function deleteDownload(id) {
  if (!confirm("Delete this download and its files?")) return;
  await fetch(`/api/downloads/${id}`, { method: "DELETE" });
  loadDownloads();
}

// ── Downloads Page ─────────────────────────────────
async function loadDownloads() {
  const res = await fetch("/api/downloads");
  const downloads = await res.json();

  const container = document.getElementById("download-list");
  if (!container) return;

  if (downloads.length === 0) {
    container.innerHTML = "<p class='text-muted text-center'>No downloads yet.</p>";
    return;
  }

  container.innerHTML = downloads.map((d) => `
    <div class="download-item" id="dl-${d.id}">
      <div class="download-header">
        <strong>${d.repo_id}</strong>
        <span class="badge ${badgeClass(d.status)}">${d.status}</span>
      </div>
      <div class="progress-bar">
        <div class="progress" style="width: ${d.progress_pct || 0}%"></div>
      </div>
      <div class="download-info">
        <span>${Math.round(d.progress_pct || 0)}%</span>
        ${d.error_message ? `<span class="text-danger">${d.error_message}</span>` : ""}
        <span class="text-muted">${fmtDate(d.created_at)}</span>
      </div>
      <div class="download-actions">
        ${d.status === "active"
          ? `<button class="btn-sm btn-warning" onclick="cancelDownload('${d.id}')">Cancel</button>`
          : ""}
        ${["completed", "failed", "cancelled"].includes(d.status)
          ? `<button class="btn-sm btn-danger" onclick="deleteDownload('${d.id}')">Delete</button>`
          : ""}
      </div>
    </div>
  `).join("");
}

// ── Models Page ────────────────────────────────────
async function searchModels() {
  const input = document.getElementById("search-input");
  const sort = document.getElementById("sort-select");
  const q = input ? input.value.trim() : "";
  const sortVal = sort ? sort.value : "downloads";

  const url = `/api/models?q=${encodeURIComponent(q)}&sort=${sortVal}&limit=50`;
  const res = await fetch(url);
  const models = await res.json();

  const container = document.getElementById("model-results");
  if (!container) return;

  if (Array.isArray(models) && models.length === 0) {
    container.innerHTML = "<p class='text-muted text-center'>No models found.</p>";
    return;
  }

  container.innerHTML = models.map((m) => `
    <div class="model-card">
      <div class="model-name">${m.id}</div>
      <div class="model-meta">
        <span>⬇ ${m.downloads || 0}</span>
        <span>♥ ${m.likes || 0}</span>
        ${m.pipeline_tag ? `<span>${m.pipeline_tag}</span>` : ""}
      </div>
      <div class="model-tags">
        ${(m.tags || []).slice(0, 4).map((t) => `<span class="tag">${t}</span>`).join("")}
      </div>
      <button onclick="startDownloadFrom('${m.id}')">Download</button>
    </div>
  `).join("");
}

function startDownloadFrom(repoId) {
  fetch("/api/downloads", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ repo_id: repoId }),
  }).then((res) => {
    if (res.ok) showToast(`Added ${repoId}`);
  });
}

// ── Schedule Page ──────────────────────────────────
async function loadSchedules() {
  const res = await fetch("/api/schedules");
  const schedules = await res.json();

  const body = document.getElementById("schedule-body");
  if (!body) return;

  if (schedules.length === 0) {
    body.innerHTML = "<tr><td colspan='4' class='text-muted'>No schedules configured.</td></tr>";
    return;
  }

  body.innerHTML = schedules.map((s) => `
    <tr>
      <td>${s.repo_id}</td>
      <td>${s.cron_expression}</td>
      <td>${s.enabled ? "Yes" : "No"}</td>
      <td>
        <button class="btn-sm btn-danger" onclick="deleteSchedule(${s.id})">Delete</button>
      </td>
    </tr>
  `).join("");
}

async function addSchedule() {
  const repo = document.getElementById("sched-repo").value.trim();
  const cron = document.getElementById("sched-cron").value.trim();
  if (!repo || !cron) return;

  const res = await fetch("/api/schedules", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ repo_id: repo, cron_expression: cron }),
  });

  if (res.ok) {
    document.getElementById("sched-repo").value = "";
    document.getElementById("sched-cron").value = "";
    loadSchedules();
  }
}

async function deleteSchedule(id) {
  if (!confirm("Delete this schedule?")) return;
  await fetch(`/api/schedules/${id}`, { method: "DELETE" });
  loadSchedules();
}

// ── File Browser ───────────────────────────────────
async function loadFiles(path) {
  path = path || undefined;
  const res = await fetch(`/api/files?${path ? "path=" + encodeURIComponent(path) : ""}`);
  const data = await res.json();

  // Breadcrumb
  const bc = document.getElementById("breadcrumb");
  if (bc) {
    if (data.path) {
      const parts = data.path.split("/").filter(Boolean);
      bc.innerHTML =
        `<a href="#" onclick="loadFiles()">📁 Root</a>` +
        parts.map((p, i) => {
          const sub = "/" + parts.slice(0, i + 1).join("/");
          return ` <span>›</span> <a href="#" onclick="loadFiles('${sub}')">${p}</a>`;
        }).join("");
    }
  }

  const body = document.getElementById("file-body");
  if (!body) return;

  body.innerHTML = (data.items || []).map((item) => {
    if (item.is_dir) {
      return `<tr>
        <td class="file-dir" onclick="loadFiles('${item.path}')">📁 ${item.name}</td>
        <td>—</td>
        <td></td>
      </tr>`;
    }
    return `<tr>
      <td>📄 ${item.name}</td>
      <td>${fmtBytes(item.size)}</td>
      <td>${new Date(item.modified * 1000).toLocaleString()}</td>
    </tr>`;
  }).join("");

  if (data.parent) {
    body.innerHTML = `<tr>
      <td class="file-dir" onclick="loadFiles('${data.parent}')">📁 ..</td>
      <td>—</td><td></td>
    </tr>` + body.innerHTML;
  }
}

// ── Settings ───────────────────────────────────────
async function loadSettings() {
  const res = await fetch("/api/settings");
  const settings = await res.json();

  const mc = document.getElementById("max-concurrent");
  const mw = document.getElementById("max-workers");
  if (mc && settings.max_concurrent) mc.value = settings.max_concurrent;
  if (mw && settings.max_workers) mw.value = settings.max_workers;
}

async function saveSettings() {
  const data = {
    max_concurrent: document.getElementById("max-concurrent").value,
    max_workers: document.getElementById("max-workers").value,
  };

  await fetch("/api/settings", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });

  showToast("Settings saved");
}

async function setHFToken() {
  const token = document.getElementById("hf-token").value.trim();
  if (!token) return;

  const res = await fetch("/api/settings/hf-token", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ token }),
  });

  const data = await res.json();
  if (res.ok) {
    showToast("HF token saved");
    document.getElementById("hf-token").value = "";
  } else {
    showToast(data.error, "error");
  }
}

// ── Dashboard ──────────────────────────────────────
async function loadDashboard() {
  try {
    const res = await fetch("/api/downloads");
    const downloads = await res.json();

    const active = downloads.filter((d) => d.status === "active").length;
    const completed = downloads.filter((d) => d.status === "completed").length;

    const elDownloads = document.getElementById("stat-downloads");
    const elActive = document.getElementById("stat-active");
    const elCompleted = document.getElementById("stat-completed");
    const elScheduled = document.getElementById("stat-schedules");

    if (elDownloads) elDownloads.textContent = downloads.length;
    if (elActive) elActive.textContent = active;
    if (elCompleted) elCompleted.textContent = completed;

    const tbody = document.getElementById("recent-downloads");
    if (tbody) {
      const recent = downloads.slice(0, 5);
      if (recent.length === 0) {
        tbody.innerHTML =
          '<tr><td colspan="4">No downloads yet. <a href="/models">Search models</a> to get started.</td></tr>';
        return;
      }
      tbody.innerHTML = recent
        .map(
          (d) => `
          <tr>
            <td>${d.repo_id}</td>
            <td><span class="badge ${badgeClass(d.status)}">${d.status}</span></td>
            <td>${Math.round(d.progress_pct || 0)}%</td>
            <td>${fmtDate(d.created_at)}</td>
          </tr>`,
        )
        .join("");
    }

    const sRes = await fetch("/api/schedules");
    const schedules = await sRes.json();
    if (elScheduled) elScheduled.textContent = schedules.length;
  } catch (e) {
    console.error("Failed to load dashboard:", e);
  }
}

// ── Toast Notification ─────────────────────────────
function showToast(msg, type = "info") {
  const toast = document.createElement("div");
  toast.className = `toast toast-${type}`;
  toast.textContent = msg;
  document.body.appendChild(toast);
  setTimeout(() => toast.remove(), 3000);
}

// ── SSE Progress Stream ────────────────────────────
function startProgressStream() {
  const es = new EventSource("/api/progress");

  es.addEventListener("progress", (e) => {
    const data = JSON.parse(e.data);
    const row = document.getElementById(`dl-${data.id}`);
    if (row) {
      const bar = row.querySelector(".progress");
      if (bar) bar.style.width = data.progress_pct + "%";
    }
  });

  es.addEventListener("status", (e) => {
    const data = JSON.parse(e.data);
    if (data.status === "completed") showToast(`${data.repo_id} completed`);
    if (data.status === "failed") showToast(data.message, "error");
    // Refresh
    if (location.pathname === "/downloads") loadDownloads();
    if (location.pathname === "/") loadDashboard();
  });
}

// ── Init ───────────────────────────────────────────
document.addEventListener("DOMContentLoaded", () => {
  // Set active nav
  const links = document.querySelectorAll(".nav-links a");
  links.forEach((a) => {
    if (a.href === location.href) a.classList.add("active");
  });

  // Route-specific loads
  switch (location.pathname) {
    case "/":
      loadDashboard();
      break;
    case "/models":
      searchModels();
      break;
    case "/downloads":
      loadDownloads();
      break;
    case "/schedule":
      loadSchedules();
      break;
    case "/browser":
      loadFiles();
      break;
    case "/settings":
      loadSettings();
      break;
  }

  startProgressStream();
});