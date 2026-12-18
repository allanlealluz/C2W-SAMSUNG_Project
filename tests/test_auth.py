from models import find_user


def test_public_pages_render(client):
    for url in ("/", "/login", "/cadastro"):
        assert client.get(url).status_code == 200


def test_login_redirects_to_role_dashboard(client):
    response = client.post(
        "/login", data={"email": "admin@test.dev", "senha": "admin123"}
    )
    assert response.status_code == 302
    assert "/dashboard_admin" in response.headers["Location"]

    client.get("/logout")
    response = client.post(
        "/login", data={"email": "prof@test.dev", "senha": "prof123"}
    )
    assert "/dashboard_professor" in response.headers["Location"]

    client.get("/logout")
    response = client.post(
        "/login", data={"email": "aluno@test.dev", "senha": "aluno123"}
    )
    assert "/dashboard_aluno" in response.headers["Location"]


def test_login_with_wrong_password_fails(client):
    response = client.post(
        "/login", data={"email": "aluno@test.dev", "senha": "errada"}, follow_redirects=True
    )
    assert response.status_code == 200
    assert "incorretos" in response.get_data(as_text=True)


def test_registration_always_creates_student(client, app):
    response = client.post(
        "/cadastro",
        data={
            "nome": "Nova Pessoa",
            "email": "nova@test.dev",
            "senha": "senha123",
            "confirmar_senha": "senha123",
            "tipo": "admin",  # tentativa de escalada de privilégio
        },
        follow_redirects=True,
    )
    assert response.status_code == 200

    with app.app_context():
        user = find_user("nova@test.dev")
        assert user is not None
        assert user["tipo"] == "aluno"


def test_passwords_are_hashed(app):
    with app.app_context():
        user = find_user("aluno@test.dev")
        assert user["senha"] != "aluno123"
        assert user["senha"].startswith("scrypt:")
