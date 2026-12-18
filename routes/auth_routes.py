"""Autenticação: home, login, cadastro e logout."""
import re

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from models import create_user, find_user, get_cursos
from security import hash_password, verify_password

auth_bp = Blueprint("auth", __name__)

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _dashboard_url(tipo: str) -> str:
    if tipo == "admin":
        return url_for("admin.dashboard_admin")
    if tipo == "professor":
        return url_for("teacher.dashboard_professor")
    return url_for("student.dashboard_aluno")


@auth_bp.route("/")
def index():
    return render_template("home.html", cursos=get_cursos())


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user"):
        return redirect(_dashboard_url(session.get("tipo", "aluno")))

    if request.method == "POST":
        email = (request.form.get("email") or "").strip()
        senha = request.form.get("senha") or ""
        user = find_user(email) if email else None

        if user and verify_password(user["senha"], senha):
            session.clear()
            session["user"] = user["id"]
            session["tipo"] = user["tipo"]
            session["nome"] = user["nome"]
            flash(f"Bem-vindo(a) de volta, {user['nome']}!", "success")

            destino = request.values.get("next")
            if destino and destino.startswith("/") and not destino.startswith("//"):
                return redirect(destino)
            return redirect(_dashboard_url(user["tipo"]))

        flash("Email ou senha incorretos.", "error")

    return render_template("login.html")


@auth_bp.route("/cadastro", methods=["GET", "POST"])
def cadastro():
    if request.method == "POST":
        nome = (request.form.get("nome") or "").strip()
        email = (request.form.get("email") or "").strip()
        senha = request.form.get("senha") or ""
        confirmar = request.form.get("confirmar_senha") or ""

        erros = []
        if len(nome) < 3:
            erros.append("O nome precisa ter pelo menos 3 caracteres.")
        if not EMAIL_REGEX.match(email):
            erros.append("Informe um email válido.")
        if len(senha) < 6:
            erros.append("A senha precisa ter pelo menos 6 caracteres.")
        if senha != confirmar:
            erros.append("As senhas não coincidem.")
        if not erros and find_user(email):
            erros.append("Já existe uma conta com este email.")

        if erros:
            for erro in erros:
                flash(erro, "error")
            return render_template("cadastro.html", form=request.form), 400

        # Auto-cadastro cria sempre um aluno. Professores são cadastrados por um admin.
        create_user(nome, email, hash_password(senha), "aluno")
        flash("Conta criada com sucesso! Faça login para continuar.", "success")
        return redirect(url_for("auth.login"))

    return render_template("cadastro.html", form={})


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("Você saiu da sua conta.", "info")
    return redirect(url_for("auth.login"))
