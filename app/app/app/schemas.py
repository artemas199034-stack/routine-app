from datetime import date
from typing import Optional
from pydantic import BaseModel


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
