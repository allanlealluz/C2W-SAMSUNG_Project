"""Decorators de autenticação e autorização."""
from functools import wraps

from flask import abort, flash, redirect, request, session, url_for


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user" not in session:
            flash("Faça login para continuar.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def role_required(*roles):
    """Exige login e um dos perfis informados (aluno, professor, admin)."""

    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if session.get("tipo") not in roles:
                abort(403)
            return view(*args, **kwargs)

        return wrapped

    return decorator
