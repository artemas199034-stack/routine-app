from datetime import date, timedelta
from pathlib import Path
from typing import List

from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from . import models, schemas
from .database import Base, engine, get_db

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Routine & Habits MVP")

STATIC_DIR = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def root():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/tasks", response_model=List[schemas.TaskOut])
def list_tasks(date_str: str | None = None, db: Session = Depends(get_db)):
    target = date.fromisoformat(date_str) if date_str else date.today()
    return (
        db.query(models.Task)
        .filter(models.Task.date == target)
        .order_by(models.Task.time.is_(None), models.Task.time, models.Task.id)
        .all()
    )


@app.post("/api/tasks", response_model=schemas.TaskOut)
def create_task(payload: schemas.TaskCreate, db: Session = Depends(get_db)):
    task = models.Task(
        title=payload.title.strip(),
        time=payload.time or None,
        difficulty=max(1, min(3, payload.difficulty)),
        date=payload.date or date.today(),
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@app.patch("/api/tasks/{task_id}", response_model=schemas.TaskOut)
def update_task(task_id: int, payload: schemas.TaskUpdate, db: Session = Depends(get_db)):
    task = db.query(models.Task).get(task_id)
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


@app.post("/api/tasks/{task_id}/move-tomorrow", response_model=schemas.TaskOut)
def move_task_tomorrow(task_id: int, db: Session = Depends(get_db)):
    task = db.query(models.Task).get(task_id)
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
    tasks = (
        db.query(models.Task)
        .filter(
            models.Task.date == today,
            models.Task.difficulty == 3,
            models.Task.completed == False,  # noqa: E712
        )
        .all()
    )
    for t in tasks:
        t.date = tomorrow
    db.commit()
    return {"moved": len(tasks)}


@app.delete("/api/tasks/{task_id}")
def delete_task(task_id: int, db: Session = Depends(get_db)):
    task = db.query(models.Task).get(task_id)
    if not task:
        raise HTTPException(404, "Task not found")
    db.delete(task)
    db.commit()
    return {"ok": True}


@app.get("/api/habits", response_model=List[schemas.HabitOut])
def list_habits(db: Session = Depends(get_db)):
    return db.query(models.Habit).order_by(models.Habit.id).all()


@app.post("/api/habits", response_model=schemas.HabitOut)
def create_habit(payload: schemas.HabitCreate, db: Session = Depends(get_db)):
    habit = models.Habit(name=payload.name.strip())
    db.add(habit)
    db.commit()
    db.refresh(habit)
    return habit


@app.post("/api/habits/{habit_id}/toggle", response_model=schemas.HabitOut)
def toggle_habit(habit_id: int, db: Session = Depends(get_db)):
    habit = db.query(models.Habit).get(habit_id)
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
    habit = db.query(models.Habit).get(habit_id)
    if not habit:
        raise HTTPException(404, "Habit not found")
    db.delete(habit)
    db.commit()
    return {"ok": True}


@app.get("/api/replacements", response_model=List[schemas.ReplacementOut])
def list_replacements(db: Session = Depends(get_db)):
    return db.query(models.Replacement).order_by(models.Replacement.id).all()


@app.post("/api/replacements", response_model=schemas.ReplacementOut)
def create_replacement(payload: schemas.ReplacementCreate, db: Session = Depends(get_db)):
    rep = models.Replacement(
        trigger=payload.trigger.strip(),
        bad_habit=payload.bad_habit.strip(),
        good_action=payload.good_action.strip(),
    )
    db.add(rep)
    db.commit()
    db.refresh(rep)
    return rep


@app.post("/api/replacements/{rep_id}/activate", response_model=schemas.ReplacementOut)
def activate_replacement(rep_id: int, db: Session = Depends(get_db)):
    rep = db.query(models.Replacement).get(rep_id)
    if not rep:
        raise HTTPException(404, "Replacement not found")
    rep.count += 1
    db.commit()
    db.refresh(rep)
    return rep


@app.delete("/api/replacements/{rep_id}")
def delete_replacement(rep_id: int, db: Session = Depends(get_db)):
    rep = db.query(models.Replacement).get(rep_id)
    if not rep:
        raise HTTPException(404, "Replacement not found")
    db.delete(rep)
    db.commit()
    return {"ok": True}
