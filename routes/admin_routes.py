"""Área do administrador: cursos, usuários e professores."""
import sqlite3

from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from decorators import role_required
from models import (
    count_usuarios_por_tipo,
    create_curso,
    create_user,
    delete_curso,
    delete_usuario,
    find_user_by_id,
    get_curso_by_id,
    get_cursos,
    list_usuarios,
    update_curso,
    update_usuario_tipo,
)
from security import IMAGE_EXTENSIONS, hash_password, save_upload

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/dashboard_admin")
@role_required("admin")
def dashboard_admin():
    return render_template(
        "dashboard_admin.html",
        user=find_user_by_id(session["user"]),
        contagens=count_usuarios_por_tipo(),
        cursos=get_cursos(),
    )


@admin_bp.route("/dashboard_admin/criar_curso", methods=["GET", "POST"])
@role_required("admin")
def criar_curso():
    if request.method == "POST":
        titulo = (request.form.get("titulo") or "").strip()
        descricao = (request.form.get("descricao") or "").strip()

        if not titulo or not descricao:
            flash("Todos os campos são obrigatórios.", "error")
            return redirect(url_for("admin.criar_curso"))

        try:
            imagem_nome = save_upload(request.files.get("file"), "cursos", IMAGE_EXTENSIONS)
        except ValueError as exc:
            flash(str(exc), "error")
            return redirect(url_for("admin.criar_curso"))

        create_curso(titulo, descricao, imagem_nome)
        flash("Curso criado com sucesso!", "success")
        return redirect(url_for("admin.dashboard_admin"))

    return render_template("criar_curso.html")


@admin_bp.route("/dashboard_admin/gerenciar_cursos", methods=["GET"])
@role_required("admin")
def gerenciar_cursos():
    return render_template("gerenciar_curso.html", cursos=get_cursos())


@admin_bp.route("/dashboard_admin/gerenciar_usuarios")
@role_required("admin")
def gerenciar_usuarios():
    return render_template("gerenciar_usuarios.html", usuarios=list_usuarios())


@admin_bp.route("/dashboard_admin/alterar_usuario/<int:user_id>", methods=["POST"])
@role_required("admin")
def alterar_usuario(user_id):
    tipo = request.form.get("tipo")
    if tipo not in ("aluno", "professor"):
        flash("Tipo de usuário inválido.", "error")
        return redirect(url_for("admin.gerenciar_usuarios"))

    alvo = find_user_by_id(user_id)
    if not alvo or alvo["tipo"] == "admin":
        flash("Usuário não encontrado.", "error")
        return redirect(url_for("admin.gerenciar_usuarios"))

    update_usuario_tipo(user_id, tipo)
    flash("Tipo de usuário atualizado com sucesso.", "success")
    return redirect(url_for("admin.gerenciar_usuarios"))


@admin_bp.route("/dashboard_admin/excluir_usuario/<int:user_id>", methods=["POST"])
@role_required("admin")
def excluir_usuario(user_id):
    alvo = find_user_by_id(user_id)
    if not alvo or alvo["tipo"] == "admin" or user_id == session["user"]:
        flash("Este usuário não pode ser excluído.", "error")
        return redirect(url_for("admin.gerenciar_usuarios"))

    delete_usuario(user_id)
    flash("Usuário excluído com sucesso.", "success")
    return redirect(url_for("admin.gerenciar_usuarios"))


@admin_bp.route("/dashboard_admin/editar_curso/<int:curso_id>", methods=["GET", "POST"])
@role_required("admin")
def editar_curso(curso_id):
    curso = get_curso_by_id(curso_id)
    if not curso:
        flash("Curso não encontrado.", "error")
        return redirect(url_for("admin.gerenciar_cursos"))

    if request.method == "POST":
        novo_nome = (request.form.get("nome") or "").strip()
        nova_descricao = (request.form.get("descricao") or "").strip()
        if not novo_nome or not nova_descricao:
            flash("Nome e descrição são obrigatórios.", "error")
            return redirect(url_for("admin.editar_curso", curso_id=curso_id))
        update_curso(curso_id, novo_nome, nova_descricao)
        flash("Curso atualizado com sucesso.", "success")
        return redirect(url_for("admin.gerenciar_cursos"))

    return render_template("editar_curso.html", curso=curso)


@admin_bp.route("/dashboard_admin/excluir_curso/<int:curso_id>", methods=["POST"])
@role_required("admin")
def excluir_curso(curso_id):
    if not get_curso_by_id(curso_id):
        flash("Curso não encontrado.", "error")
    else:
        delete_curso(curso_id)
        flash("Curso excluído com sucesso.", "success")
    return redirect(url_for("admin.gerenciar_cursos"))


@admin_bp.route("/dashboard_admin/cadastrar_professor", methods=["GET", "POST"])
@role_required("admin")
def cadastrar_professor():
    if request.method == "POST":
        nome = (request.form.get("nome") or "").strip()
        email = (request.form.get("email") or "").strip()
        senha = request.form.get("senha") or ""

        if len(nome) < 3 or not email or len(senha) < 6:
            flash("Preencha nome, email e uma senha com pelo menos 6 caracteres.", "error")
            return redirect(url_for("admin.cadastrar_professor"))

        try:
            create_user(nome, email, hash_password(senha), "professor")
        except sqlite3.IntegrityError:
            flash("Erro: o email já está em uso. Tente outro.", "error")
            return redirect(url_for("admin.cadastrar_professor"))

        flash("Professor cadastrado com sucesso!", "success")
        return redirect(url_for("admin.gerenciar_usuarios"))

    return render_template("cadastrar_professor.html")
