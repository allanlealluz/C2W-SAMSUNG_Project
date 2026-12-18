import pytest

from app import create_app
from models import create_user, init_db
from security import hash_password


@pytest.fixture()
def app(tmp_path):
    app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-secret",
            "DATABASE": str(tmp_path / "test.db"),
            "UPLOAD_FOLDER": str(tmp_path / "uploads"),
            "CSRF_ENABLED": False,
            "AUTO_INIT_DB": False,
        }
    )
    with app.app_context():
        init_db()
        create_user("Admin", "admin@test.dev", hash_password("admin123"), "admin")
        create_user("Professor", "prof@test.dev", hash_password("prof123"), "professor")
        create_user("Aluno", "aluno@test.dev", hash_password("aluno123"), "aluno")
    yield app


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def login(client):
    def _login(email, senha):
        return client.post(
            "/login", data={"email": email, "senha": senha}, follow_redirects=True
        )

    return _login
