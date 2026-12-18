"""Área do aluno: dashboard, cursos, aulas e progresso."""
from flask import (
    Blueprint,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from decorators import role_required
from models import (
    atualizar_conclusao_aula,
    find_user_by_id,
    get_aula,
    get_curso_by_id,
    get_cursos_disponiveis,
    get_cursos_inscritos,
    get_db,
    get_modulos_com_aulas,
    get_perguntas_by_aula,
    get_progresso_aluno_detalhado,
    get_respostas_aluno_aula,
    inscrever_aluno_curso,
    inserir_resposta,
    marcar_aula_concluida,
    registrar_progresso_atividade,
    resposta_existe,
)

student_bp = Blueprint("student", __name__)


@student_bp.route("/dashboard_aluno")
@role_required("aluno")
def dashboard_aluno():
    user_id = session["user"]
    return render_template(
        "dashboard_aluno.html",
        user=find_user_by_id(user_id),
        cursos_inscritos=get_cursos_inscritos(user_id),
        cursos_disponiveis=get_cursos_disponiveis(user_id),
    )


@student_bp.route("/ver_curso/<int:curso_id>", methods=["GET"])
@role_required("aluno")
def ver_curso(curso_id):
    curso = get_curso_by_id(curso_id)
    if not curso:
        flash("Curso não encontrado.", "error")
        return redirect(url_for("student.dashboard_aluno"))

    return render_template(
        "ver_curso.html",
        curso=curso,
        modulos_com_aulas=get_modulos_com_aulas(curso_id, session["user"]),
    )


@student_bp.route("/ver_aula/<int:aula_id>", methods=["GET", "POST"])
@role_required("aluno")
def ver_aula(aula_id):
    user_id = session["user"]
    aula = get_aula(aula_id)
    if not aula:
        flash("Aula não encontrada.", "error")
        return redirect(url_for("student.dashboard_aluno"))

    perguntas = get_perguntas_by_aula(aula_id)

    if request.method == "POST":
        # Fallback sem JavaScript: salva as respostas enviadas pelo formulário.
        db = get_db()
        try:
            for pergunta in perguntas:
                resposta = (request.form.get(f"resposta_{pergunta['id']}") or "").strip()
                if resposta and not resposta_existe(user_id, pergunta["id"], aula_id):
                    inserir_resposta(user_id, pergunta["id"], resposta, aula_id)
            db.commit()
            registrar_progresso_atividade(user_id, 2, aula_id)
            if atualizar_conclusao_aula(user_id, aula_id):
                flash("Respostas enviadas! Aula concluída.", "success")
            else:
                flash("Respostas enviadas com sucesso!", "success")
        except Exception as exc:  # noqa: BLE001 - erro exibido ao usuário
            db.rollback()
            flash(f"Erro ao enviar respostas: {exc}", "error")
        return redirect(url_for("student.ver_aula", aula_id=aula_id))

    respostas_aluno = {
        resposta["pergunta_id"]: resposta["resposta"]
        for resposta in get_respostas_aluno_aula(user_id, aula_id)
    }
    todas_respondidas = all(pergunta["id"] in respostas_aluno for pergunta in perguntas)

    db = get_db()
    secoes_concluidas = [
        row["section_id"]
        for row in db.execute(
            """SELECT section_id FROM progresso_atividades
               WHERE user_id = ? AND aula_id = ? AND completou = 1""",
            (user_id, aula_id),
        ).fetchall()
    ]
    aula_concluida = (
        db.execute(
            "SELECT 1 FROM progresso_aulas WHERE user_id = ? AND aula_id = ? AND concluida = 1",
            (user_id, aula_id),
        ).fetchone()
        is not None
    )

    return render_template(
        "ver_aula.html",
        aula=aula,
        perguntas=perguntas,
        respostas_aluno=respostas_aluno,
        todas_respondidas=todas_respondidas,
        secoes_concluidas=secoes_concluidas,
        aula_concluida=aula_concluida,
    )


@student_bp.route("/responder_atividade/<int:aula_id>", methods=["POST"])
@role_required("aluno")
def responder_atividade(aula_id):
    user_id = session["user"]
    if not get_aula(aula_id):
        return jsonify({"error": "Aula não encontrada."}), 404

    data = (request.get_json(silent=True) or {}).get("respostas", [])
    if not data:
        return jsonify({"error": "Nenhuma resposta fornecida."}), 400

    db = get_db()
    try:
        for item in data:
            pergunta_id = item.get("pergunta_id")
            resposta = (item.get("resposta") or "").strip()
            if not pergunta_id or not resposta:
                continue
            pertence_a_aula = db.execute(
                "SELECT 1 FROM perguntas WHERE id = ? AND aula_id = ?", (pergunta_id, aula_id)
            ).fetchone()
            if not pertence_a_aula:
                return jsonify({"error": "Pergunta inválida para esta aula."}), 400
            if not resposta_existe(user_id, pergunta_id, aula_id):
                inserir_resposta(user_id, pergunta_id, resposta, aula_id)
        db.commit()

        registrar_progresso_atividade(user_id, 2, aula_id)
        concluiu = atualizar_conclusao_aula(user_id, aula_id)
        return jsonify(
            {"message": "Respostas enviadas com sucesso!", "concluiu": concluiu}
        ), 200
    except Exception as exc:  # noqa: BLE001
        db.rollback()
        return jsonify({"error": f"Erro ao enviar respostas: {exc}"}), 500


@student_bp.route("/update_progress", methods=["POST"])
@role_required("aluno")
def update_progress():
    user_id = session["user"]
    data = request.get_json(silent=True) or {}
    section_id = data.get("section")
    aula_id = data.get("aula_id")

    if not isinstance(section_id, int) or not isinstance(aula_id, int):
        return jsonify({"error": "Dados insuficientes para processar o progresso."}), 400
    if not get_aula(aula_id):
        return jsonify({"error": "Aula não encontrada."}), 404

    try:
        registrar_progresso_atividade(user_id, section_id, aula_id)
        concluiu = atualizar_conclusao_aula(user_id, aula_id)
        return jsonify(
            {"message": "Progresso atualizado com sucesso!", "concluiu": concluiu}
        ), 200
    except Exception as exc:  # noqa: BLE001
        return jsonify({"error": f"Erro ao atualizar progresso: {exc}"}), 500


@student_bp.route("/concluir_aula/<int:aula_id>", methods=["POST"])
@role_required("aluno")
def concluir_aula(aula_id):
    aula = get_aula(aula_id)
    if not aula:
        flash("Aula não encontrada.", "error")
        return redirect(url_for("student.dashboard_aluno"))

    if marcar_aula_concluida(session["user"], aula_id):
        flash("Aula concluída com sucesso!", "success")
    else:
        flash("Aula já foi concluída anteriormente.", "info")
    return redirect(url_for("student.ver_curso", curso_id=aula["curso_id"]))


@student_bp.route("/inscrever_curso/<int:curso_id>", methods=["POST"])
@role_required("aluno")
def inscrever_curso(curso_id):
    resultado = inscrever_aluno_curso(session["user"], curso_id)
    mensagens = {
        "sucesso": ("Inscrição realizada com sucesso!", "success"),
        "inscrito": ("Você já está inscrito neste curso.", "info"),
        "inexistente": ("Curso não encontrado.", "error"),
    }
    mensagem, categoria = mensagens.get(resultado, ("Erro ao tentar inscrever-se no curso.", "error"))
    flash(mensagem, categoria)
    return redirect(url_for("student.dashboard_aluno"))


@student_bp.route("/progresso_aluno", methods=["GET"])
@role_required("aluno")
def progresso_aluno():
    return render_template(
        "progresso_aluno.html",
        progresso_aluno=get_progresso_aluno_detalhado(session["user"]),
    )
