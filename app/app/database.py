from sqlalchemy import Column, Integer, String, Boolean, Date, DateTime
from sqlalchemy.sql import func
from .database import Base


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
