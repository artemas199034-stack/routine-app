import os
from datetime import date, timedelta
from pathlib import Path

from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy import Column, Integer, String, Boolean, Date, DateTime, create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker
from sqlalchemy.sql import func
from typing import List, Optional

# ============ БАЗА ДАННЫХ ============
DATABASE_URL = os.getenv("DATABASE_URL")
if DATABASE_URL and DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

if DATABASE_URL:
    engine = create_engine(DATABASE_URL, pool_pre_ping=True)
else:
    engine = create_engine("sqlite:///./routine.db", connect_args={"check_same_thread": False})

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ============ МОДЕЛИ ============
class Task(Base):
    __tablename__ = "tasks"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    time = Column(String(10), nullable=True)
    difficulty = Column(Integer, default=1)
    completed = Column(Boolean, default=False)
    date = Column(Date, nullable=False)
    created_at = Column(DateTime, server_default=func.now())


class Habit(Base):
    __tablename__ = "habits"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    streak = Column(Integer, default=0)
    best_streak = Column(Integer, default=0)
    last_done = Column(Date, nullable=True)
    created_at = Column(DateTime, server_default=func.now())


class Replacement(Base):
    __tablename__ = "replacements"
    id = Column(Integer, primary_key=True, index=True)
    trigger = Column(String(255), nullable=False)
    bad_habit = Column(String(255), nullable=False)
    good_action = Column(String(255), nullable=False)
    count = Column(Integer, default=0)
    created_at = Column(DateTime, server_default=func.now())


Base.metadata.create_all(bind=engine)


# ============ СХЕМЫ ============
class TaskCreate(BaseModel):
    title: str
    time: Optional[str] = None
    difficulty: int = 1
    date: Optional[date] = None


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    time: Optional[str] = None
    difficulty: Optional[int] = None
    completed: Optional[bool] = None
    date: Optional[date] = None


class TaskOut(BaseModel):
    id: int
    title: str
    time: Optional[str]
    difficulty: int
    completed: bool
    date: date

    class Config:
        from_attributes = True


class HabitCreate(BaseModel):
    name: str


class HabitOut(BaseModel):
    id: int
    name: str
    streak: int
    best_streak: int
    last_done: Optional[date]

    class Config:
        from_attributes = True


class ReplacementCreate(BaseModel):
    trigger: str
    bad_habit: str
    good_action: str


class ReplacementOut(BaseModel):
    id: int
    trigger: str
    bad_habit: str
    good_action: str
    count: int

    class Config:
        from_attributes = True


# ============ АВТОСОЗДАНИЕ СТАТИКИ ============
STATIC_DIR = Path(__file__).parent / "static"
STATIC_DIR.mkdir(exist_ok=True)

INDEX_HTML = """<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Распорядок и привычки</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <link rel="stylesheet" href="/static/styles.css" />
</head>
<body class="bg-slate-950 text-slate-100 min-h-screen">
  <div class="max-w-5xl mx-auto px-4 py-6">
    <header class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6">
      <h1 class="text-2xl font-bold tracking-tight">📅 Распорядок и привычки</h1>
      <div id="energy-mode" class="flex gap-2">
        <button data-mode="max" class="energy-btn px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-sm">Максимум</button>
        <button data-mode="normal" class="energy-btn px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-sm">Норма</button>
        <button data-mode="zero" class="energy-btn px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-sm">На нуле</button>
      </div>
    </header>

    <div id="zero-banner" class="hidden mb-4 p-4 rounded-xl bg-amber-900/40 border border-amber-700 flex flex-col sm:flex-row sm:items-center gap-3">
      <p class="text-amber-200 text-sm flex-1">Режим «На нуле»: тяжёлые задачи приглушены.</p>
      <button id="btn-move-hard" class="px-4 py-2 rounded-lg bg-amber-600 hover:bg-amber-500 text-white text-sm font-medium">
        Перенести сложные дела на завтра
      </button>
    </div>

    <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <section class="bg-slate-900 rounded-2xl p-5 border border-slate-800">
        <h2 class="text-lg font-semibold mb-4">🗓 Задачи на сегодня</h2>
        <form id="task-form" class="grid grid-cols-1 sm:grid-cols-12 gap-2 mb-4">
          <input name="time" type="time" class="sm:col-span-3 bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-sm" />
          <input name="title" type="text" required placeholder="Название задачи" class="sm:col-span-6 bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-sm" />
          <select name="difficulty" class="sm:col-span-2 bg-slate-800 border border-slate-700 rounded-lg px-2 py-2 text-sm">
            <option value="1">1 · Легко</option>
            <option value="2">2 · Средне</option>
            <option value="3">3 · Тяжело</option>
          </select>
          <button type="submit" class="sm:col-span-1 bg-indigo-600 hover:bg-indigo-500 rounded-lg px-3 py-2 text-sm font-medium">+</button>
        </form>
        <ul id="task-list" class="space-y-2"></ul>
        <p id="tasks-empty" class="text-slate-500 text-sm hidden">На сегодня задач нет.</p>
      </section>

      <section class="bg-slate-900 rounded-2xl p-5 border border-slate-800">
        <h2 class="text-lg font-semibold mb-4">🔥 Новые привычки</h2>
        <form id="habit-form" class="flex gap-2 mb-4">
          <input name="name" type="text" required placeholder="Например: 10 минут медитации" class="flex-1 bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-sm" />
          <button type="submit" class="bg-indigo-600 hover:bg-indigo-500 rounded-lg px-4 py-2 text-sm font-medium">+</button>
        </form>
        <ul id="habit-list" class="space-y-2"></ul>
        <p id="habits-empty" class="text-slate-500 text-sm hidden">Привычек пока нет.</p>
      </section>

      <section class="bg-slate-900 rounded-2xl p-5 border border-slate-800 lg:col-span-2">
        <h2 class="text-lg font-semibold mb-4">♻️ Замещение вредных привычек</h2>
        <p class="text-slate-400 text-sm mb-4">Формула: <span class="text-slate-200">Триггер → Вредная привычка → Полезная замена</span></p>
        <form id="rep-form" class="grid grid-cols-1 sm:grid-cols-12 gap-2 mb-4">
          <input name="trigger" type="text" required placeholder="Триггер (стресс)" class="sm:col-span-3 bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-sm" />
          <input name="bad_habit" type="text" required placeholder="Вредная привычка (сигарета)" class="sm:col-span-3 bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-sm" />
          <input name="good_action" type="text" required placeholder="Замена (стакан воды)" class="sm:col-span-4 bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-sm" />
          <button type="submit" class="sm:col-span-2 bg-indigo-600 hover:bg-indigo-500 rounded-lg px-4 py-2 text-sm font-medium">Добавить</button>
        </form>
        <div id="rep-list" class="grid grid-cols-1 md:grid-cols-2 gap-3"></div>
        <p id="reps-empty" class="text-slate-500 text-sm hidden">Карточек замещения пока нет.</p>
      </section>
    </div>
  </div>
  <script src="/static/app.js"></script>
</body>
</html>
"""

STYLES_CSS = """body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
.energy-btn.active { background-color: #4f46e5; color: #fff; box-shadow: 0 0 0 2px rgba(99, 102, 241, .35); }
.task-row { transition: opacity .25s ease, transform .2s ease; }
.task-row.dimmed { opacity: 0.35; filter: grayscale(0.6); }
.task-row.completed .task-title { text-decoration: line-through; color: #64748b; }
.habit-card.done { border-color: #10b981; background-color: rgba(16, 185, 129, .08); }
@keyframes fadeIn { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: none; } }
.fade-in { animation: fadeIn .2s ease-out; }
"""

APP_JS = """let currentEnergy = localStorage.getItem("energyMode") || "normal";

async function api(path, options = {}) {
  const res = await fetch(path, { headers: { "Content-Type": "application/json" }, ...options });
  if (!res.ok) { const text = await res.text(); throw new Error(`API ${path} failed: ${res.status} ${text}`); }
  return res.status === 204 ? null : res.json();
}

function escapeHtml(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function applyEnergyMode() {
  document.querySelectorAll(".energy-btn").forEach((btn) => btn.classList.toggle("active", btn.dataset.mode === currentEnergy));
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
    await api(`/api/tasks/${t.id}`, { method: "PATCH", body: JSON.stringify({ completed: e.target.checked }) });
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
      body: JSON.stringify({ title: fd.get("title"), time: fd.get("time") || null, difficulty: Number(fd.get("difficulty")) }),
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
      <button class="habit-toggle w-9 h-9 rounded-full flex items-center justify-center text-lg ${doneToday ? "bg-emerald-600 text-white" : "bg-slate-700 hover:bg-slate-600 text-slate-200"}">
        ${doneToday ? "✓" : "+"}
      </button>
      <div class="flex-1 min-w-0">
        <div class="font-medium truncate">${escapeHtml(h.name)}</div>
        <div class="text-xs text-slate-400">Серия: <span class="text-orange-300 font-semibold">${h.streak}</span> дн.${h.best_streak ? ` · рекорд ${h.best_streak}` : ""}</div>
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
    await api("/api/habits", { method: "POST", body: JSON.stringify({ name: fd.get("name") }) });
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
          <button class="rep-activate px-3 py-1.5 rounded-md bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-medium">Сработал триггер — сделал замену</button>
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
      body: JSON.stringify({ trigger: fd.get("trigger"), bad_habit: fd.get("bad_habit"), good_action: fd.get("good_action") }),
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
"""

# Записываем статику при старте (на случай эфемерной ФС)
(STATIC_DIR / "index.html").write_text(INDEX_HTML, encoding="utf-8")
(STATIC_DIR / "styles.css").write_text(STYLES_CSS, encoding="utf-8")
(STATIC_DIR / "app.js").write_text(APP_JS, encoding="utf-8")


# ============ ПРИЛОЖЕНИЕ ============
app = FastAPI(title="Routine & Habits MVP")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def root():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/tasks", response_model=List[TaskOut])
def list_tasks(date_str: str | None = None, db: Session = Depends(get_db)):
    target = date.fromisoformat(date_str) if date_str else date.today()
    return (
        db.query(Task)
        .filter(Task.date == target)
        .order_by(Task.time.is_(None), Task.time, Task.id)
        .all()
    )


@app.post("/api/tasks", response_model=TaskOut)
def create_task(payload: TaskCreate, db: Session = Depends(get_db)):
    task = Task(
        title=payload.title.strip(),
        time=payload.time or None,
        difficulty=max(1, min(3, payload.difficulty)),
        date=payload.date or date.today(),
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@app.patch("/api/tasks/{task_id}", response_model=TaskOut)
def update_task(task_id: int, payload: TaskUpdate, db: Session = Depends(get_db)):
    task = db.query(Task).get(task_id)
    if not task:
        raise HTTPException(404, "Task not found")
    data = payload.model_dump(exclude_unset=True)
    if "difficulty" in data:
        data["difficulty"] = max(1, min(3, data["difficulty"]))
    for k, v in data.items():
        setattr(task, k, v)
    db.commit()
    db.refresh(task)
    return task


@app.post("/api/tasks/{task_id}/move-tomorrow", response_model=TaskOut)
def move_task_tomorrow(task_id: int, db: Session = Depends(get_db)):
    task = db.query(Task).get(task_id)
    if not task:
        raise HTTPException(404, "Task not found")
    task.date = task.date + timedelta(days=1)
    db.commit()
    db.refresh(task)
    return task


@app.post("/api/tasks/move-hard-tomorrow")
def move_hard_tomorrow(db: Session = Depends(get_db)):
    today = date.today()
    tomorrow = today + timedelta(days=1)
    tasks = db.query(Task).filter(Task.date == today, Task.difficulty == 3, Task.completed == False).all()  # noqa: E712
    for t in tasks:
        t.date = tomorrow
    db.commit()
    return {"moved": len(tasks)}


@app.delete("/api/tasks/{task_id}")
def delete_task(task_id: int, db: Session = Depends(get_db)):
    task = db.query(Task).get(task_id)
    if not task:
        raise HTTPException(404, "Task not found")
    db.delete(task)
    db.commit()
    return {"ok": True}


@app.get("/api/habits", response_model=List[HabitOut])
def list_habits(db: Session = Depends(get_db)):
    return db.query(Habit).order_by(Habit.id).all()


@app.post("/api/habits", response_model=HabitOut)
def create_habit(payload: HabitCreate, db: Session = Depends(get_db)):
    habit = Habit(name=payload.name.strip())
    db.add(habit)
    db.commit()
    db.refresh(habit)
    return habit


@app.post("/api/habits/{habit_id}/toggle", response_model=HabitOut)
def toggle_habit(habit_id: int, db: Session = Depends(get_db)):
    habit = db.query(Habit).get(habit_id)
    if not habit:
        raise HTTPException(404, "Habit not found")
    today = date.today()
    if habit.last_done == today:
        habit.streak = max(0, habit.streak - 1)
        habit.last_done = today - timedelta(days=1) if habit.streak > 0 else None
    else:
        if habit.last_done == today - timedelta(days=1):
            habit.streak += 1
        else:
            habit.streak = 1
        habit.last_done = today
        if habit.streak > habit.best_streak:
            habit.best_streak = habit.streak
    db.commit()
    db.refresh(habit)
    return habit


@app.delete("/api/habits/{habit_id}")
def delete_habit(habit_id: int, db: Session = Depends(get_db)):
    habit = db.query(Habit).get(habit_id)
    if not habit:
        raise HTTPException(404, "Habit not found")
    db.delete(habit)
    db.commit()
    return {"ok": True}


@app.get("/api/replacements", response_model=List[ReplacementOut])
def list_replacements(db: Session = Depends(get_db)):
    return db.query(Replacement).order_by(Replacement.id).all()


@app.post("/api/replacements", response_model=ReplacementOut)
def create_replacement(payload: ReplacementCreate, db: Session = Depends(get_db)):
    rep = Replacement(
        trigger=payload.trigger.strip(),
        bad_habit=payload.bad_habit.strip(),
        good_action=payload.good_action.strip(),
    )
    db.add(rep)
    db.commit()
    db.refresh(rep)
    return rep


@app.post("/api/replacements/{rep_id}/activate", response_model=ReplacementOut)
def activate_replacement(rep_id: int, db: Session = Depends(get_db)):
    rep = db.query(Replacement).get(rep_id)
    if not rep:
        raise HTTPException(404, "Replacement not found")
    rep.count += 1
    db.commit()
    db.refresh(rep)
    return rep


@app.delete("/api/replacements/{rep_id}")
def delete_replacement(rep_id: int, db: Session = Depends(get_db)):
    rep = db.query(Replacement).get(rep_id)
    if not rep:
        raise HTTPException(404, "Replacement not found")
    db.delete(rep)
    db.commit()
    return {"ok": True}
