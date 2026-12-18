from models import create_curso, criar_aula, criar_modulos, get_db


def _setup_course(app):
    with app.app_context():
        curso_id = create_curso("Robótica", "Curso de teste")
        modulo_id = criar_modulos(curso_id, "Módulo 1", "Intro", 2)
        aula_id = criar_aula(
            modulo_id, curso_id, "Aula 1", "Descrição", "Conteúdo",
            ["Pergunta 1?", "Pergunta 2?"], None,
        )
    return curso_id, aula_id


def test_student_progress_and_answers(client, login, app):
    curso_id, aula_id = _setup_course(app)
    login("aluno@test.dev", "aluno123")

    assert client.post(f"/inscrever_curso/{curso_id}").status_code == 302

    # Seção 1 (conteúdo) concluída
    response = client.post("/update_progress", json={"section": 1, "aula_id": aula_id})
    assert response.status_code == 200
    assert response.get_json()["concluiu"] is False

    # Responde as duas perguntas
    with app.app_context():
        db = get_db()
        pergunta_ids = [row["id"] for row in db.execute("SELECT id FROM perguntas WHERE aula_id = ?", (aula_id,))]

    response = client.post(
        f"/responder_atividade/{aula_id}",
        json={"respostas": [
            {"pergunta_id": pergunta_ids[0], "resposta": "Resposta 1"},
            {"pergunta_id": pergunta_ids[1], "resposta": "Resposta 2"},
        ]},
    )
    assert response.status_code == 200
    assert response.get_json()["concluiu"] is True

    with app.app_context():
        db = get_db()
        progresso = db.execute(
            "SELECT concluida FROM progresso_aulas WHERE user_id = 3 AND aula_id = ?", (aula_id,)
        ).fetchone()
        assert progresso is not None and progresso["concluida"] == 1
        total_respostas = db.execute(
            "SELECT COUNT(*) FROM respostas WHERE user_id = 3 AND aula_id = ?", (aula_id,)
        ).fetchone()[0]
        assert total_respostas == 2


def test_duplicate_enrollment_is_ignored(client, login, app):
    curso_id, _ = _setup_course(app)
    login("aluno@test.dev", "aluno123")
    client.post(f"/inscrever_curso/{curso_id}")
    response = client.post(f"/inscrever_curso/{curso_id}", follow_redirects=True)
    assert "já está inscrito" in response.get_data(as_text=True)
