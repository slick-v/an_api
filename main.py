# main.py
import logging
import os
import time
from fastapi import FastAPI, Depends, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

import models, schemas
from db import engine, get_db
from auth import hash_password, verify_password, create_access_token, get_current_user
from rate_limit import check_login_limit, clear_login_limit

models.Base.metadata.create_all(bind=engine)  # creates the notes table
with engine.begin() as conn:
    conn.execute(text("CREATE INDEX IF NOT EXISTS ix_notes_owner_id_id ON notes (owner_id, id)"))

logger = logging.getLogger("uvicorn.error")


app = FastAPI()


# Time every request, and log the slow ones
SLOW_MS = 500

@app.middleware("http")
async def measure_time(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    ms = (time.perf_counter() - start) * 1000
    response.headers["Server-Timing"] = f"app;dur={ms:.1f}"
    if ms > SLOW_MS:
        logger.warning("SLOW %s %s %s %.0f ms", request.method, request.url.path, response.status_code, ms)
    return response

@app.get("/health")
def health():
    return {"status": "ok"}


# Is the database reachable too? Point your uptime monitor here.
@app.get("/ready")
def ready(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ready"}


# Database down or unreachable: log it and send a clear 503
@app.exception_handler(OperationalError)
def database_error(request: Request, exc: OperationalError):
    logger.error("Database error on %s %s: %s", request.method, request.url.path, exc.orig)
    return JSONResponse(status_code=503, content={"detail": "Service is busy, please try again soon"})

app.add_middleware(
    CORSMiddleware,
    # allow_origins=["*"],  # fine for learning; restrict later
    allow_origins=[os.getenv("FRONTEND_URL", "http://localhost:5173")],
    allow_methods=["*"],
    allow_headers=["*"],
)
# --------------------AUTH------------------------------------
# REGISTER
@app.post("/register", response_model=schemas.UserResponse)
def register(user: schemas.UserCreate, db: Session = Depends(get_db)):
    if db.query(models.User).filter(models.User.email == user.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    new_user = models.User(email=user.email, hashed_password=hash_password(user.password))
    db.add(new_user)
    # db.commit()
    try:
        db.commit()
    except IntegrityError:  # someone else registered this email a moment ago
        db.rollback()
        raise HTTPException(status_code=400, detail="Email already registered")
    db.refresh(new_user)
    return new_user

# LOGIN
@app.post("/login",response_model=schemas.Token)
# def login(form: OAuth2PasswordRequestForm = Depends(), db:Session = Depends(get_db)):
#      # form.username holds the email
#     user = db.query(models.User).filter(models.User.email == form.username).first()
#     if not user or not verify_password(form.password, user.hashed_password):
#         raise HTTPException(status_code=401, detail="Wrong email or password")
#     return {"access_token": create_access_token(user.id)}
def login(form: OAuth2PasswordRequestForm = Depends(), db:Session = Depends(get_db)):
    # form.username holds the email
    check_login_limit(form.username)  # before the slow password check
    user = db.query(models.User).filter(models.User.email == form.username).first()
    if not user or not verify_password(form.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Wrong email or password")
    clear_login_limit(form.username)
    return {"access_token": create_access_token(user.id)}


@app.get("/me", response_model=schemas.UserResponse)
def me(current_user: models.User = Depends(get_current_user)):
    return current_user


# --------------------NOTES-----------------------------------


def get_own_note(note_id: int, db: Session, user: models.User):
    note = db.query(models.Note).filter(
        models.Note.id == note_id, models.Note.owner_id == user.id
    ).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    return note
# CREATE
@app.post("/notes", response_model=schemas.NoteResponse)
def create_note(note:schemas.NoteCreate, db:Session=Depends(get_db),
                user: models.User = Depends(get_current_user)):
    new_note = models.Note(**note.model_dump(), owner_id=user.id)
    db.add(new_note)
    db.commit()
    db.refresh(new_note)
    return new_note

# READ
@app.get("/notes", response_model=list[schemas.NoteResponse])
def get_notes(
    limit: int = Query(20, ge=1, le=100), before_id: int | None = None,
    db:Session = Depends(get_db),  user: models.User = Depends(get_current_user)):

    query = db.query(models.Note).filter(models.Note.owner_id == user.id)
    if before_id is not None:
        query = query.filter(models.Note.id < before_id)
    # return db.query(models.Note).filter(models.Note.owner_id == user.id).all()
    return query.order_by(models.Note.id.desc()).limit(limit).all()


# UPDATE
@app.put("/notes/{note_id}", response_model=schemas.NoteResponse)
def update_note(note_id:int, data:schemas.NoteCreate, db:Session=Depends(get_db),
                user: models.User = Depends(get_current_user)):
    note = get_own_note(note_id, db, user)
    note.title = data.title
    note.content = data.content
    db.commit()
    db.refresh(note)
    return note

# DELETE
@app.delete("/notes/{note_id}")
def delete_note(note_id: int, db: Session = Depends(get_db),
                user: models.User = Depends(get_current_user)):
    note = get_own_note(note_id, db, user)
    db.delete(note)
    db.commit()
    return {"message": "Note deleted"}