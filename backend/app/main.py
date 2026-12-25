# Creates the app and connects all the parts
import logging
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from app import models
from app.config import FRONTEND_URL
from app.database import engine
from app.routers import auth, health, notes

SLOW_MS = 500

logger = logging.getLogger("uvicorn.error")

models.Base.metadata.create_all(bind=engine)  # creates missing tables
with engine.begin() as conn:
    conn.execute(text("CREATE INDEX IF NOT EXISTS ix_notes_owner_id_id ON notes (owner_id, id)"))

app = FastAPI(title="Notes API")


# Time every request, and log the slow ones
@app.middleware("http")
async def measure_time(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    ms = (time.perf_counter() - start) * 1000
    response.headers["Server-Timing"] = f"app;dur={ms:.1f}"
    if ms > SLOW_MS:
        logger.warning("SLOW %s %s %s %.0f ms", request.method, request.url.path, response.status_code, ms)
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_URL],
    allow_methods=["*"],
    allow_headers=["*"],
)


# Database down or unreachable: log it and send a clear 503
@app.exception_handler(OperationalError)
def database_error(request: Request, exc: OperationalError):
    logger.error("Database error on %s %s: %s", request.method, request.url.path, exc.orig)
    return JSONResponse(status_code=503, content={"detail": "Service is busy, please try again soon"})


app.include_router(health.router)
app.include_router(auth.router)
app.include_router(notes.router)
