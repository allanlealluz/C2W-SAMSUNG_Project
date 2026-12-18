"""Utilitários de segurança: senhas, CSRF e upload de arquivos."""
import os
import secrets
import uuid
from hashlib import sha256

from flask import abort, current_app, request, session
from markupsafe import Markup
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}
MATERIAL_EXTENSIONS = {"pdf", "doc", "docx", "txt", "md", "ppt", "pptx"}


# ---------------------------------------------------------------------------
# Senhas
# ---------------------------------------------------------------------------
def hash_password(password: str) -> str:
    """Gera um hash forte (scrypt por padrão no Werkzeug)."""
    return generate_password_hash(password)


def verify_password(stored_hash: str, password: str) -> bool:
    """Confere a senha, aceitando hashes legados de SHA-256 sem salt."""
    if not stored_hash or not password:
        return False
    if stored_hash.startswith(("scrypt:", "pbkdf2:", "argon2")):
        return check_password_hash(stored_hash, password)
    # Compatibilidade com bancos antigos que guardavam SHA-256 puro.
    legacy = sha256(password.encode("utf-8")).hexdigest()
    return secrets.compare_digest(stored_hash, legacy)


# ---------------------------------------------------------------------------
# CSRF
# ---------------------------------------------------------------------------
def get_csrf_token() -> str:
    if "_csrf_token" not in session:
        session["_csrf_token"] = secrets.token_urlsafe(32)
    return session["_csrf_token"]


def csrf_field():
    """Retorna o input hidden pronto para uso nos formulários Jinja."""
    return Markup(
        f'<input type="hidden" name="csrf_token" value="{get_csrf_token()}">'
    )


def validate_csrf() -> None:
    if not current_app.config.get("CSRF_ENABLED", True):
        return
    if request.method in ("GET", "HEAD", "OPTIONS", "TRACE"):
        return

    token = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
    expected = session.get("_csrf_token")
    if not token or not expected or not secrets.compare_digest(token, expected):
        abort(400, description="Token CSRF inválido ou ausente. Recarregue a página.")


def init_csrf(app) -> None:
    @app.before_request
    def _check_csrf():
        validate_csrf()

    @app.context_processor
    def _inject_csrf():
        return {"csrf_token": get_csrf_token, "csrf_field": csrf_field}


# ---------------------------------------------------------------------------
# Uploads
# ---------------------------------------------------------------------------
def save_upload(file_storage, subfolder: str, allowed_extensions: set[str]) -> str | None:
    """Salva um upload com nome único e retorna o caminho relativo a UPLOAD_FOLDER.

    Levanta ValueError se a extensão não for permitida.
    """
    if not file_storage or not file_storage.filename:
        return None

    filename = secure_filename(file_storage.filename)
    extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if extension not in allowed_extensions:
        permitidas = ", ".join(sorted(allowed_extensions))
        raise ValueError(f"Formato não permitido. Envie um arquivo do tipo: {permitidas}.")

    folder = os.path.join(current_app.config["UPLOAD_FOLDER"], subfolder)
    os.makedirs(folder, exist_ok=True)

    stored_name = f"{uuid.uuid4().hex}.{extension}"
    file_storage.save(os.path.join(folder, stored_name))
    return f"{subfolder}/{stored_name}"
