"""Área do professor: criação de conteúdo, avaliação e análises."""
from collections import defaultdict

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
    criar_aula,
    criar_modulos,
    find_user_by_id,
    get_alunos,
    get_aulas_por_modulo,
    get_curso_by_id,
    get_cursos,
    get_db,
    get_modulos_by_curso_id,
    get_pergunta_by_id,
    get_progresso_by_aula,
    get_respostas_by_aula,
    get_student_scores,
    get_student_scores_by_module,
    resp_aluno,
    update_nota_resposta,
)
from security import MATERIAL_EXTENSIONS, save_upload
from utils import (
    classificar_aluno,
    generate_cluster_plot,
    generate_performance_by_module_plot,
    generate_performance_plot,
    generate_student_performance_plot,
    kmeans_clustering,
    prever_notas,
)

teacher_bp = Blueprint("teacher", __name__)


@teacher_bp.route("/dashboard_professor")
@role_required("professor")
def dashboard_professor():
    user_data = find_user_by_id(session["user"])

    alunos_dict = {}
    for aluno_id, nome, nota, concluida, titulo in get_student_scores():
        dados = alunos_dict.setdefault(
            nome, {"id": aluno_id, "total_notas": 0, "num_notas": 0}
        )
        if nota is not None:
            dados["total_notas"] += nota
            dados["num_notas"] += 1

    alunos_media = []
    for nome, dados in alunos_dict.items():
        media = dados["total_notas"] / dados["num_notas"] if dados["num_notas"] else None
        alunos_media.append(
            {
                "id": dados["id"],
                "nome": nome,
                "media": round(media, 2) if media is not None else "Sem respostas",
            }
        )
    alunos_media.sort(key=lambda x: x["media"] if isinstance(x["media"], float) else -1, reverse=True)

    medias = [aluno["media"] for aluno in alunos_media if isinstance(aluno["media"], float)]
    media_geral = round(sum(medias) / len(medias), 2) if medias else "—"

    return render_template(
        "dashboard_professor.html",
        user=user_data,
        alunos=alunos_media,
        media_geral=media_geral,
        total_com_notas=len(medias),
    )


@teacher_bp.route("/Criar_Aula", methods=["GET", "POST"])
@role_required("professor")
def criar_aula():
    if request.method == "POST":
        titulo = (request.form.get("titulo") or "").strip()
        descricao = (request.form.get("descricao") or "").strip()
        modulo_id = request.form.get("modulo_id", type=int)
        curso_id = request.form.get("curso_id", type=int)
        conteudo = (request.form.get("conteudo") or "").strip()
        perguntas = request.form.getlist("perguntas[]")

        if not titulo or not descricao or not modulo_id or not curso_id:
            flash("Preencha título, descrição, curso e módulo.", "error")
            return redirect(url_for("teacher.criar_aula"))

        modulo_valido = get_db().execute(
            "SELECT 1 FROM modulos WHERE id = ? AND curso_id = ?", (modulo_id, curso_id)
        ).fetchone()
        if not modulo_valido:
            flash("O módulo selecionado não pertence ao curso escolhido.", "error")
            return redirect(url_for("teacher.criar_aula"))

        try:
            arquivo = save_upload(request.files.get("file"), "materiais", MATERIAL_EXTENSIONS)
        except ValueError as exc:
            flash(str(exc), "error")
            return redirect(url_for("teacher.criar_aula"))

        try:
            criar_aula(
                modulo_id,
                curso_id,
                titulo,
                descricao,
                conteudo or None,
                perguntas,
                arquivo,
            )
            flash("Aula criada com sucesso!", "success")
            return redirect(url_for("teacher.dashboard_professor"))
        except Exception as exc:  # noqa: BLE001
            flash(f"Erro ao criar a aula: {exc}", "error")
            return redirect(url_for("teacher.criar_aula"))

    return render_template("criar_aula.html", cursos=get_cursos())


@teacher_bp.route("/api/get_modulos/<int:curso_id>", methods=["GET"])
@role_required("professor")
def get_modulos(curso_id):
    modulos = get_modulos_by_curso_id(curso_id)
    return jsonify({"modulos": [{"id": m["id"], "titulo": m["titulo"]} for m in modulos]})


@teacher_bp.route("/criar_modulo", methods=["GET", "POST"])
@role_required("professor")
def criar_modulo():
    if request.method == "POST":
        titulo = (request.form.get("titulo") or "").strip()
        descricao = (request.form.get("descricao") or "").strip()
        curso_id = request.form.get("curso_id", type=int)

        if not titulo or not descricao or not curso_id or not get_curso_by_id(curso_id):
            flash("Todos os campos são obrigatórios.", "error")
            return redirect(url_for("teacher.criar_modulo"))

        try:
            criar_modulos(curso_id, titulo, descricao, session["user"])
            flash("Módulo criado com sucesso!", "success")
            return redirect(url_for("teacher.dashboard_professor"))
        except Exception as exc:  # noqa: BLE001
            flash(f"Erro ao criar o módulo: {exc}", "error")
            return redirect(url_for("teacher.criar_modulo"))

    return render_template("criar_modulo.html", cursos=get_cursos())


@teacher_bp.route("/dashboard_professor/feedbacks")
@role_required("professor")
def ver_feedbacks():
    feedbacks = defaultdict(lambda: defaultdict(dict))
    progresso_por_aluno = {}
    total_alunos = set()
    notas_por_curso = defaultdict(lambda: defaultdict(list))
    notas_por_aula = defaultdict(list)
    alunos_scores = get_student_scores()
    plot_url = None
    previsoes = {}
    medias_por_curso = {}
    medias_por_aula = {}
    feedback_texto = []

    try:
        cursos = get_cursos()
        if not cursos:
            flash("Cadastre um curso para ver feedbacks.", "info")
            return redirect(url_for("teacher.dashboard_professor"))

        for curso in cursos:
            curso_id, curso_nome = curso["id"], curso["nome"]
            for modulo in get_modulos_by_curso_id(curso_id):
                for aula in get_aulas_por_modulo(modulo["id"]):
                    respostas = get_respostas_by_aula(aula["id"])
                    feedbacks[curso_nome][modulo["titulo"]][aula["titulo"]] = respostas
                    for aluno in get_progresso_by_aula(aula["id"]) or []:
                        total_alunos.add(aluno["nome"])
                        progresso_por_aluno[aluno["nome"]] = aluno["concluida"]
                    for resposta in respostas:
                        if resposta["nota"] is not None:
                            notas_por_aula[aula["titulo"]].append(resposta["nota"])
                            notas_por_curso[curso_nome][modulo["titulo"]].append(resposta["nota"])

        medias_por_aula = {
            aula: sum(notas) / len(notas) for aula, notas in notas_por_aula.items() if notas
        }
        medias_por_curso = {
            curso: {
                modulo: (sum(notas) / len(notas) if notas else 0)
                for modulo, notas in modulos.items()
            }
            for curso, modulos in notas_por_curso.items()
        }

        alunos_data = defaultdict(lambda: {"historico": [], "id": None})
        for aluno_id, nome, nota, progresso, aula in alunos_scores:
            if nota is None:
                continue
            if alunos_data[nome]["id"] is None:
                alunos_data[nome]["id"] = aluno_id
            alunos_data[nome]["historico"].append(
                {"nota": nota, "progresso": progresso or 0, "aula": aula}
            )

        if alunos_data:
            previsoes = prever_notas(alunos_data)
            for nome, dados in previsoes.items():
                notas_historico = [entry["nota"] for entry in alunos_data[nome]["historico"]]
                dados["classificacao"] = classificar_aluno(notas_historico)
            plot_url = generate_performance_plot(alunos_data, previsoes)

        feedback_texto = gerar_feedback_textual(
            medias_por_aula, medias_por_curso, previsoes, progresso_por_aluno
        )
    except Exception as exc:  # noqa: BLE001
        flash(f"Erro ao carregar feedbacks: {exc}", "error")

    return render_template(
        "feedbacks_professor.html",
        feedbacks={curso: dict(modulos) for curso, modulos in feedbacks.items()},
        plot_url=plot_url,
        previsoes=previsoes,
        total_alunos=len(total_alunos),
        feedback_texto=feedback_texto,
        medias_por_aula=medias_por_aula,
        medias_por_curso=medias_por_curso,
    )


@teacher_bp.route("/dashboard_professor/avaliar_alunos", methods=["GET"])
@role_required("professor")
def avaliar_alunos():
    return render_template("avaliar_alunos.html", alunos=get_alunos())


@teacher_bp.route("/dashboard_professor/analisar_aluno/<int:aluno_id>", methods=["GET", "POST"])
@role_required("professor")
def analisar_aluno(aluno_id):
    if request.method == "POST":
        nota = request.form.get("nota", type=float)
        resposta_id = request.form.get("resposta_id", type=int)

        if nota is None or not 0 <= nota <= 10:
            return {"error": "Informe uma nota entre 0 e 10."}, 400
        if not resposta_id:
            return {"error": "Resposta inválida."}, 400

        db = get_db()
        pertence = db.execute(
            "SELECT 1 FROM respostas WHERE id = ? AND user_id = ?", (resposta_id, aluno_id)
        ).fetchone()
        if not pertence:
            return {"error": "Resposta não encontrada para este aluno."}, 404

        try:
            update_nota_resposta(resposta_id, nota)
            pendentes = [resp for resp in resp_aluno(aluno_id) if resp["nota"] is None]
            if not pendentes:
                return {"redirect": url_for("teacher.avaliar_alunos")}, 200
            return {"status": "Nota adicionada com sucesso!"}, 200
        except Exception as exc:  # noqa: BLE001
            return {"error": f"Erro ao adicionar nota: {exc}"}, 500

    pendentes = [resp for resp in resp_aluno(aluno_id) if resp["nota"] is None]
    perguntas = []
    for resp in pendentes:
        pergunta = get_pergunta_by_id(resp["pergunta_id"])
        if not pergunta:
            continue
        perguntas.append(
            {
                "resposta_id": resp["id"],
                "pergunta_texto": pergunta["texto"],
                "resposta_texto": resp["resposta"],
            }
        )

    return render_template("analisar_aluno.html", perguntas=perguntas, aluno_id=aluno_id)


@teacher_bp.route("/dashboard_professor/update_nota_resposta", methods=["POST"])
@role_required("professor")
def update_nota_resposta_route():
    data = request.get_json(silent=True) or {}
    resposta_id = data.get("resposta_id")
    nota = data.get("nota")

    if not resposta_id or nota is None:
        return jsonify({"error": "Dados inválidos."}), 400
    try:
        nota = float(nota)
    except (TypeError, ValueError):
        return jsonify({"error": "Nota inválida."}), 400
    if not 0 <= nota <= 10:
        return jsonify({"error": "A nota deve estar entre 0 e 10."}), 400

    try:
        update_nota_resposta(resposta_id, nota)
        return jsonify({"success": True}), 200
    except Exception as exc:  # noqa: BLE001
        return jsonify({"error": f"Erro ao atualizar nota: {exc}"}), 500


@teacher_bp.route("/dashboard_professor/analisar_desempenho", methods=["GET"])
@role_required("professor")
def analisar_desempenho():
    alunos_data = get_student_scores_by_module()
    if not alunos_data:
        flash("Nenhum dado disponível para análise ainda.", "info")
        return redirect(url_for("teacher.dashboard_professor"))

    try:
        performance_by_topic_plot_url = generate_performance_by_module_plot(alunos_data)
        X, labels, centroids = kmeans_clustering(alunos_data)
        if X is None or labels is None or centroids is None:
            flash("Não foi possível agrupar os alunos: dados insuficientes.", "warning")
            return redirect(url_for("teacher.dashboard_professor"))
        plot_url = generate_cluster_plot(X, labels, centroids, alunos_data)
        student_performance_plot_url = generate_student_performance_plot(alunos_data)
    except Exception as exc:  # noqa: BLE001
        flash(f"Erro ao analisar desempenho: {exc}", "error")
        return redirect(url_for("teacher.dashboard_professor"))

    return render_template(
        "analisar_desempenho.html",
        plot_url=plot_url,
        student_performance_plot_url=student_performance_plot_url,
        performance_by_topic_plot_url=performance_by_topic_plot_url,
        alunos_data=alunos_data,
    )


def gerar_feedback_textual(medias_por_aula, medias_por_curso, previsoes, progresso_por_aluno):
    feedback = []

    if medias_por_aula:
        feedback.append("Médias por Aula:")
        for aula, media in medias_por_aula.items():
            if isinstance(media, (int, float)):
                feedback.append(f"Aula {aula}: média {media:.2f}")
            else:
                feedback.append(f"Aula {aula}: sem respostas suficientes")

    if medias_por_curso:
        feedback.append("Médias por Curso:")
        for curso, modulos in medias_por_curso.items():
            for modulo, media in modulos.items():
                feedback.append(f"{curso} / {modulo}: média {media:.2f}")

    if previsoes:
        feedback.append("Previsões:")
        for aluno, dados in previsoes.items():
            feedback.append(f"Aluno {aluno}: previsão {round(dados.get('proxima_nota', 0), 2)}")

    if progresso_por_aluno:
        feedback.append("Progresso por Aluno:")
        for aluno, progresso in progresso_por_aluno.items():
            feedback.append(f"Aluno {aluno}: progresso {progresso}")

    return feedback
