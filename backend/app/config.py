# All settings from environment variables, in one place
import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./notes.db")
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")
REDIS_URL = os.getenv("REDIS_URL")
SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-change-me")  # set a real one on Render
