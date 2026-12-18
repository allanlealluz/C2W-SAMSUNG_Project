def test_anonymous_is_redirected_to_login(client):
    response = client.get("/dashboard_aluno")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_student_cannot_open_admin_area(client, login):
    login("aluno@test.dev", "aluno123")
    assert client.get("/dashboard_admin").status_code == 403


def test_teacher_cannot_open_student_area(client, login):
    login("prof@test.dev", "prof123")
    assert client.get("/dashboard_aluno").status_code == 403


def test_admin_area_requires_post_for_deletion(client, login):
    login("admin@test.dev", "admin123")
    # A exclusão só aceita POST, nunca um link GET.
    assert client.get("/dashboard_admin/excluir_curso/1").status_code == 405


def test_csrf_protection_blocks_post_without_token(tmp_path):
    from app import create_app

    app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "csrf-test",
            "DATABASE": str(tmp_path / "csrf.db"),
            "UPLOAD_FOLDER": str(tmp_path / "uploads"),
            "CSRF_ENABLED": True,
        }
    )
    client = app.test_client()
    response = client.post(
        "/login", data={"email": "x@test.dev", "senha": "qualquer"}
    )
    assert response.status_code == 400
