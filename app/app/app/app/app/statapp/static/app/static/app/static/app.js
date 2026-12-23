let currentEnergy = localStorage.getItem("energyMode") || "normal";

async function api(path, options = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`API ${path} failed: ${res.status} ${text}`);
  }
  return res.status === 204 ? null : res.json();
}

function escapeHtml(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));
}

function applyEnergyMode() {
  document.querySelectorAll(".energy-btn").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.mode === currentEnergy);
  });
  document.getElementById("zero-banner").classList.toggle("hidden", currentEnergy !== "zero");

  document.querySelectorAll(".task-row").forEach((row) => {
    const diff = Number(row.dataset.difficulty);
    const shouldDim = currentEnergy === "zero" && diff === 3 && row.dataset.completed !== "true";
    row.classList.toggle("dimmed", shouldDim);
  });
}

function initEnergyButtons() {
  document.querySelectorAll(".energy-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      currentEnergy = btn.dataset.mode;
      localStorage.setItem("energyMode", currentEnergy);
      applyEnergyMode();
    });
  });
  applyEnergyMode();
}

async function loadTasks() {
  const tasks = await api("/api/tasks");
  const list = document.getElementById("task-list");
  const empty = document.getElementById("tasks-empty");

  list.innerHTML = "";
  if (!tasks.length) { empty.classList.remove("hidden"); return; }
  empty.classList.add("hidden");

  tasks.forEach((t) => list.appendChild(renderTask(t)));
  applyEnergyMode();
}

function difficultyBadge(d) {
  const map = {
    1: { label: "Легко",  cls: "bg-emerald-900/60 text-emerald-300 border-emerald-700" },
    2: { label: "Средне", cls: "bg-amber-900/60 text-amber-300 border-amber-700" },
    3: { label: "Тяжело", cls: "bg-rose-900/60 text-rose-300 border-rose-700" },
  };
  const m = map[d] || map[1];
  return `<span class="text-[10px] px-2 py-0.5 rounded-full border ${m.cls}">${m.label}</span>`;
}

function renderTask(t) {
  const li = document.createElement("li");
  li.className = `task-row fade-in flex items-center gap-3 bg-slate-800/60 border border-slate-700 rounded-lg px-3 py-2 ${t.completed ? "completed" : ""}`;
  li.dataset.id = t.id;
  li.dataset.difficulty = t.difficulty;
  li.dataset.completed = t.completed ? "true" : "false";

  li.innerHTML = `
    <input type="checkbox" class="task-check w-4 h-4 accent-indigo-500" ${t.completed ? "checked" : ""} />
    <div class="flex-1 min-w-0">
      <div class="flex items-center gap-2 flex-wrap">
        ${t.time ? `<span class="text-xs text-indigo-300 font-mono">${escapeHtml(t.time)}</span>` : ""}
        <span class="task-title font-medium truncate">${escapeHtml(t.title)}</span>
        ${difficultyBadge(t.difficulty)}
      </div>
    </div>
    <button class="task-move text-xs px-2 py-1 rounded-md bg-slate-700 hover:bg-slate-600">→ Завтра</button>
    <button class="task-del text-xs px-2 py-1 rounded-md bg-rose-900/60 hover:bg-rose-800 text-rose-200">✕</button>
  `;

  li.querySelector(".task-check").addEventListener("change", async (e) => {
    await api(`/api/tasks/${t.id}`, {
      method: "PATCH",
      body: JSON.stringify({ completed: e.target.checked }),
    });
    await loadTasks();
  });

  li.querySelector(".task-move").addEventListener("click", async () => {
    await api(`/api/tasks/${t.id}/move-tomorrow`, { method: "POST" });
    await loadTasks();
  });

  li.querySelector(".task-del").addEventListener("click", async () => {
    await api(`/api/tasks/${t.id}`, { method: "DELETE" });
    await loadTasks();
  });

  return li;
}

function initTaskForm() {
  document.getElementById("task-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    await api("/api/tasks", {
      method: "POST",
      body: JSON.stringify({
        title: fd.get("title"),
        time: fd.get("time") || null,
        difficulty: Number(fd.get("difficulty")),
      }),
    });
    e.target.reset();
    await loadTasks();
  });

  document.getElementById("btn-move-hard").addEventListener("click", async () => {
    await api("/api/tasks/move-hard-tomorrow", { method: "POST" });
    await loadTasks();
  });
}

async function loadHabits() {
  const habits = await api("/api/habits");
  const list = document.getElementById("habit-list");
  const empty = document.getElementById("habits-empty");
  list.innerHTML = "";
  if (!habits.length) { empty.classList.remove("hidden"); return; }
  empty.classList.add("hidden");

  const today = new Date().toISOString().slice(0, 10);

  habits.forEach((h) => {
    const doneToday = h.last_done === today;
    const li = document.createElement("li");
    li.className = `habit-card fade-in flex items-center gap-3 bg-slate-800/60 border border-slate-700 rounded-lg px-3 py-3 ${doneToday ? "done" : ""}`;
    li.innerHTML = `
      <button class="habit-toggle w-9 h-9 rounded-full flex items-center justify-center text-lg
        ${doneToday ? "bg-emerald-600 text-white" : "bg-slate-700 hover:bg-slate-600 text-slate-200"}">
        ${doneToday ? "✓" : "+"}
      </button>
      <div class="flex-1 min-w-0">
        <div class="font-medium truncate">${escapeHtml(h.name)}</div>
        <div class="text-xs text-slate-400">
          Серия: <span class="text-orange-300 font-semibold">${h.streak}</span> дн.
          ${h.best_streak ? ` · рекорд ${h.best_streak}` : ""}
        </div>
      </div>
      <button class="habit-del text-xs px-2 py-1 rounded-md bg-rose-900/60 hover:bg-rose-800 text-rose-200">✕</button>
    `;
    li.querySelector(".habit-toggle").addEventListener("click", async () => {
      await api(`/api/habits/${h.id}/toggle`, { method: "POST" });
      await loadHabits();
    });
    li.querySelector(".habit-del").addEventListener("click", async () => {
      await api(`/api/habits/${h.id}`, { method: "DELETE" });
      await loadHabits();
    });
    list.appendChild(li);
  });
}

function initHabitForm() {
  document.getElementById("habit-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    await api("/api/habits", {
      method: "POST",
      body: JSON.stringify({ name: fd.get("name") }),
    });
    e.target.reset();
    await loadHabits();
  });
}

async function loadReplacements() {
  const reps = await api("/api/replacements");
  const list = document.getElementById("rep-list");
  const empty = document.getElementById("reps-empty");
  list.innerHTML = "";
  if (!reps.length) { empty.classList.remove("hidden"); return; }
  empty.classList.add("hidden");

  reps.forEach((r) => {
    const card = document.createElement("div");
    card.className = "fade-in bg-slate-800/60 border border-slate-700 rounded-xl p-4 flex flex-col gap-3";
    card.innerHTML = `
      <div class="text-sm leading-relaxed">
        <span class="text-sky-300">${escapeHtml(r.trigger)}</span>
        <span class="text-slate-500 mx-1">→</span>
        <span class="text-rose-300">${escapeHtml(r.bad_habit)}</span>
        <span class="text-slate-500 mx-1">→</span>
        <span class="text-emerald-300">${escapeHtml(r.good_action)}</span>
      </div>
      <div class="flex items-center justify-between gap-2">
        <div class="text-xs text-slate-400">Успешных замен: <span class="text-emerald-300 font-bold text-base">${r.count}</span></div>
        <div class="flex gap-2">
          <button class="rep-activate px-3 py-1.5 rounded-md bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-medium">
            Сработал триггер — сделал замену
          </button>
          <button class="rep-del px-2 py-1.5 rounded-md bg-rose-900/60 hover:bg-rose-800 text-rose-200 text-xs">✕</button>
        </div>
      </div>
    `;
    card.querySelector(".rep-activate").addEventListener("click", async () => {
      await api(`/api/replacements/${r.id}/activate`, { method: "POST" });
      await loadReplacements();
    });
    card.querySelector(".rep-del").addEventListener("click", async () => {
      await api(`/api/replacements/${r.id}`, { method: "DELETE" });
      await loadReplacements();
    });
    list.appendChild(card);
  });
}

function initRepForm() {
  document.getElementById("rep-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    await api("/api/replacements", {
      method: "POST",
      body: JSON.stringify({
        trigger: fd.get("trigger"),
        bad_habit: fd.get("bad_habit"),
        good_action: fd.get("good_action"),
      }),
    });
    e.target.reset();
    await loadReplacements();
  });
}

document.addEventListener("DOMContentLoaded", async () => {
  initEnergyButtons();
  initTaskForm();
  initHabitForm();
  initRepForm();

  try {
    await Promise.all([loadTasks(), loadHabits(), loadReplacements()]);
  } catch (err) {
    console.error(err);
    alert("Не удалось загрузить данные. Проверьте соединение с сервером.");
  }
});
