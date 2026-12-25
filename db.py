import asyncio
import os

from fastapi import Depends
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./notes.db")

# check_same_thread is only for SQLite
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {"connect_timeout": 5}

# engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True,
                       pool_size=10, max_overflow=5)  # at most 15 connections
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

# At most 15 requests use the database at once. The rest wait here in line,
# without holding a thread, so the app can't freeze.
db_slots = asyncio.Semaphore(15)

async def db_slot():
    async with db_slots:
        yield

def get_db(_=Depends(db_slot)):
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()