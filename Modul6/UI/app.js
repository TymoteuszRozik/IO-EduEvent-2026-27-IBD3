const API_BASE = window.location.protocol === "file:" ? "http://127.0.0.1:8000" : "";

const TAB_TITLES = {
  reports: "Raporty i statystyki",
  categories: "Kategorie wydarzeń",
  users: "Użytkownicy i role",
  events: "Wydarzenia i aktywność",
};

const ROLE_OPTIONS = [
  { id: 1, name: "admin" },
  { id: 2, name: "organizer" },
  { id: 3, name: "participant" },
];

let authToken = localStorage.getItem("eduevent_token") || "";
let currentUserId = Number(localStorage.getItem("eduevent_user_id") || 0);

function showToast(message, type = "success") {
  const toast = document.getElementById("toast");
  toast.textContent = message;
  toast.className = `toast ${type}`;
  setTimeout(() => toast.classList.add("hidden"), 3500);
}

function setAuthenticatedUI(isAuth, email = "") {
  document.getElementById("login-screen").classList.toggle("hidden", isAuth);
  document.getElementById("app-layout").classList.toggle("hidden", !isAuth);
  if (email) {
    document.getElementById("logged-user-email").textContent = email;
  }
}

function logout() {
  authToken = "";
  currentUserId = 0;
  localStorage.removeItem("eduevent_token");
  localStorage.removeItem("eduevent_email");
  localStorage.removeItem("eduevent_user_id");
  setAuthenticatedUI(false);
}

async function apiFetch(path, options = {}) {
  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {}),
  };
  if (authToken) {
    headers["Authorization"] = `Bearer ${authToken}`;
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    let detail = `Błąd HTTP ${response.status}`;
    try {
      const err = await response.json();
      if (err.detail) detail = err.detail;
    } catch (_) {}

    if (response.status === 401 || response.status === 403) {
      logout();
      const loginErr = document.getElementById("login-error");
      loginErr.textContent = detail;
      loginErr.classList.remove("hidden");
    }
    throw new Error(detail);
  }
  return response.json();
}

function buildFilterQuery() {
  const params = new URLSearchParams();
  const dateFrom = document.getElementById("filter-date-from").value;
  const dateTo = document.getElementById("filter-date-to").value;
  const catId = document.getElementById("filter-category").value;

  if (dateFrom) params.set("date_from", dateFrom);
  if (dateTo) params.set("date_to", dateTo);
  if (catId) params.set("category_id", catId);
  return params.toString() ? `?${params.toString()}` : "";
}

function renderBars(containerId, dataMap) {
  const container = document.getElementById(containerId);
  const entries = Object.entries(dataMap || {});
  if (entries.length === 0) {
    container.innerHTML = `<p class="subtitle">Brak danych dla wybranych filtrów.</p>`;
    return;
  }
  const maxVal = Math.max(...entries.map(([, val]) => val), 1);
  container.innerHTML = entries
    .map(
      ([label, val]) => `
      <div class="bar-row">
        <div class="bar-meta">
          <span>${label}</span>
          <strong>${val}</strong>
        </div>
        <div class="bar-track">
          <div class="bar-fill" style="width: ${(val / maxVal) * 100}%"></div>
        </div>
      </div>`
    )
    .join("");
}

async function loadReport() {
  try {
    const query = buildFilterQuery();
    const report = await apiFetch(`/admin/reports${query}`);
    document.getElementById("kpi-events").textContent = report.total_events;
    document.getElementById("kpi-registrations").textContent = report.total_registrations;
    document.getElementById("kpi-cancellations").textContent = report.total_cancellations;
    document.getElementById("kpi-attendance").textContent = `${Math.round(report.attendance_rate * 100)}%`;

    renderBars("popular-categories-list", report.popular_categories);
    renderBars("organizer-activity-list", report.organizer_activity);
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function loadCategories() {
  try {
    const onlyActive = document.getElementById("only-active-categories").checked;
    const categories = await apiFetch(`/admin/categories?only_active=${onlyActive}`);
    const tbody = document.getElementById("categories-tbody");
    tbody.innerHTML = categories
      .map(
        (cat) => `
        <tr>
          <td>${cat.id}</td>
          <td><strong>${cat.name}</strong></td>
          <td>${cat.description || "-"}</td>
          <td>
            <span class="badge ${cat.is_active ? "badge-active" : "badge-inactive"}">
              ${cat.is_active ? "Aktywna" : "Nieaktywna"}
            </span>
          </td>
          <td class="actions-cell">
            <button class="btn btn-secondary btn-sm" onclick='openEditModal(${JSON.stringify(cat)})'>Edytuj</button>
            ${
              cat.is_active
                ? `<button class="btn btn-danger btn-sm" onclick="deactivateCategory(${cat.id})">Dezaktywuj</button>`
                : ""
            }
          </td>
        </tr>`
      )
      .join("");

    const filterSelect = document.getElementById("filter-category");
    const current = filterSelect.value;
    filterSelect.innerHTML =
      `<option value="">Wszystkie</option>` +
      categories.map((c) => `<option value="${c.id}">${c.name}</option>`).join("");
    filterSelect.value = current;
  } catch (err) {
    showToast(err.message, "error");
  }
}

window.openEditModal = function (cat) {
  document.getElementById("edit-cat-id").value = cat.id;
  document.getElementById("edit-cat-name").value = cat.name;
  document.getElementById("edit-cat-desc").value = cat.description || "";
  document.getElementById("edit-cat-active").checked = cat.is_active;
  document.getElementById("edit-modal").classList.remove("hidden");
};

window.deactivateCategory = async function (id) {
  try {
    await apiFetch(`/admin/categories/${id}/deactivate`, { method: "PATCH" });
    showToast("Kategoria została dezaktywowana.");
    await loadCategories();
  } catch (err) {
    showToast(err.message, "error");
  }
};

async function loadUsers() {
  try {
    const users = await apiFetch("/admin/users");
    const tbody = document.getElementById("users-tbody");
    tbody.innerHTML = users
      .map(
        (u) => `
        <tr>
          <td>${u.id}</td>
          <td>${u.email}${u.id === currentUserId ? " <em>(Twoje konto)</em>" : ""}</td>
          <td><span class="badge badge-active">${u.role}</span></td>
          <td>
            <select ${u.id === currentUserId ? "disabled" : ""} onchange="changeUserRole(${u.id}, this.value)">
              ${ROLE_OPTIONS.map(
                (r) =>
                  `<option value="${r.id}" ${r.name === u.role ? "selected" : ""}>${r.name}</option>`
              ).join("")}
            </select>
          </td>
        </tr>`
      )
      .join("");
  } catch (err) {
    showToast(err.message, "error");
  }
}

window.changeUserRole = async function (userId, roleId) {
  try {
    await apiFetch(`/admin/users/${userId}/role`, {
      method: "PATCH",
      body: JSON.stringify({ role_id: Number(roleId) }),
    });
    showToast("Rola użytkownika została zaktualizowana.");
    await loadUsers();
  } catch (err) {
    showToast(err.message, "error");
  }
};

async function loadEventsAndActivity() {
  try {
    const query = buildFilterQuery();
    const [events, activity] = await Promise.all([
      apiFetch(`/admin/events${query}`),
      apiFetch(`/admin/activity${query}`),
    ]);

    document.getElementById("events-tbody").innerHTML = events
      .map(
        (ev) => `
        <tr>
          <td>${ev.id}</td>
          <td><strong>${ev.title}</strong></td>
          <td>${ev.date}</td>
          <td>${ev.category}</td>
          <td>${ev.organizer}</td>
          <td>${ev.registrations}</td>
        </tr>`
      )
      .join("");

    document.getElementById("activity-tbody").innerHTML = activity
      .map(
        (act) => `
        <tr>
          <td>${act.user_id}</td>
          <td>${act.email}</td>
          <td>${act.role}</td>
          <td>${act.events_created}</td>
          <td>${act.registrations}</td>
        </tr>`
      )
      .join("");
  } catch (err) {
    showToast(err.message, "error");
  }
}

function setupNavigation() {
  document.querySelectorAll(".nav-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".nav-btn").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      const tab = btn.dataset.tab;
      document.getElementById(`tab-${tab}`).classList.add("active");
      document.getElementById("page-title").textContent = TAB_TITLES[tab];

      if (tab === "reports") loadReport();
      if (tab === "categories") loadCategories();
      if (tab === "users") loadUsers();
      if (tab === "events") loadEventsAndActivity();
    });
  });
}

document.getElementById("login-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const loginErr = document.getElementById("login-error");
  loginErr.classList.add("hidden");

  const email = document.getElementById("login-email").value;
  const password = document.getElementById("login-password").value;

  try {
    const data = await apiFetch("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    authToken = data.access_token;

    const me = await apiFetch("/users/me");
    currentUserId = me.id;

    await apiFetch("/admin/categories?only_active=false");

    localStorage.setItem("eduevent_token", authToken);
    localStorage.setItem("eduevent_email", me.email);
    localStorage.setItem("eduevent_user_id", String(currentUserId));

    setAuthenticatedUI(true, me.email);
    await Promise.all([loadCategories(), loadReport()]);
  } catch (err) {
    logout();
    loginErr.textContent = err.message;
    loginErr.classList.remove("hidden");
  }
});

document.getElementById("btn-logout").addEventListener("click", logout);

document.getElementById("report-filters-form").addEventListener("submit", (e) => {
  e.preventDefault();
  loadReport();
});

document.getElementById("btn-export-csv").addEventListener("click", async () => {
  try {
    const query = buildFilterQuery();
    const sep = query ? "&" : "?";
    const response = await fetch(`${API_BASE}/admin/reports/export${query}${sep}format=CSV`, {
      headers: { Authorization: `Bearer ${authToken}` },
    });
    if (!response.ok) throw new Error("Nie udało się wyeksportować raportu");
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "report.csv";
    a.click();
    URL.revokeObjectURL(url);
  } catch (err) {
    showToast(err.message, "error");
  }
});

document.getElementById("create-category-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const name = document.getElementById("new-cat-name").value;
  const description = document.getElementById("new-cat-desc").value;
  try {
    await apiFetch("/admin/categories", {
      method: "POST",
      body: JSON.stringify({ name, description }),
    });
    e.target.reset();
    showToast("Dodano nową kategorię.");
    await loadCategories();
  } catch (err) {
    showToast(err.message, "error");
  }
});

document.getElementById("only-active-categories").addEventListener("change", loadCategories);
document.getElementById("btn-refresh-users").addEventListener("click", loadUsers);

document.getElementById("btn-cancel-edit").addEventListener("click", () => {
  document.getElementById("edit-modal").classList.add("hidden");
});

document.getElementById("edit-category-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const id = document.getElementById("edit-cat-id").value;
  const name = document.getElementById("edit-cat-name").value;
  const description = document.getElementById("edit-cat-desc").value;
  const is_active = document.getElementById("edit-cat-active").checked;
  try {
    await apiFetch(`/admin/categories/${id}`, {
      method: "PUT",
      body: JSON.stringify({ name, description, is_active }),
    });
    document.getElementById("edit-modal").classList.add("hidden");
    showToast("Zaktualizowano kategorię.");
    await loadCategories();
  } catch (err) {
    showToast(err.message, "error");
  }
});

setupNavigation();

if (authToken) {
  const savedEmail = localStorage.getItem("eduevent_email") || "";
  apiFetch("/admin/categories?only_active=false")
    .then(async () => {
      setAuthenticatedUI(true, savedEmail);
      await Promise.all([loadCategories(), loadReport()]);
    })
    .catch(() => logout());
} else {
  setAuthenticatedUI(false);
}
