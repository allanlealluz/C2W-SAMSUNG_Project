"""Configuração central da aplicação.

Os valores podem ser sobrescritos por variáveis de ambiente (veja .env.example).
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


class Config:
    # Em produção, defina SECRET_KEY no ambiente. O fallback serve apenas para dev.
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-me")
    DATABASE = os.environ.get("DATABASE_PATH", str(BASE_DIR / "database.db"))
    UPLOAD_FOLDER = os.environ.get("UPLOAD_FOLDER", str(BASE_DIR / "static" / "uploads"))

    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB por upload

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "0") == "1"

    CSRF_ENABLED = True
    AUTO_INIT_DB = True
    DEBUG = os.environ.get("FLASK_DEBUG", "0") == "1"
