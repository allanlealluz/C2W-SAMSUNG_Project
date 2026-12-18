"""Ponto de entrada da aplicação C2W.

Uso:
    python app.py                 # inicia em modo desenvolvimento
    flask --app app run           # alternativa via CLI do Flask
    flask --app app init-db       # (re)cria as tabelas
    flask --app app create-admin # cria um administrador
    flask --app app seed-demo     # popula dados de demonstração
"""
import os

import click
from flask import Flask, render_template

from config import Config
from models import close_db, create_user, find_user, init_db
from security import hash_password, init_csrf


def create_app(config_object=None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    if config_object is not None:
        if isinstance(config_object, dict):
            app.config.update(config_object)
        else:
            app.config.from_object(config_object)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    app.teardown_appcontext(close_db)
    init_csrf(app)

    from routes.admin_routes import admin_bp
    from routes.auth_routes import auth_bp
    from routes.student_routes import student_bp
    from routes.teacher_routes import teacher_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(student_bp)
    app.register_blueprint(teacher_bp)
    app.register_blueprint(admin_bp)

    _register_error_handlers(app)
    _register_cli(app)

    if app.config.get("AUTO_INIT_DB", True):
        with app.app_context():
            init_db()

    return app


def _register_error_handlers(app: Flask) -> None:
    mensagens = {
        400: "Requisição inválida.",
        403: "Você não tem permissão para acessar esta página.",
        404: "Página não encontrada.",
        500: "Algo deu errado no servidor.",
    }

    for code, default_message in mensagens.items():

        def handler(error, code=code, default_message=default_message):
            message = getattr(error, "description", None) or default_message
            return render_template("error.html", code=code, message=message), code

        app.register_error_handler(code, handler)


def _register_cli(app: Flask) -> None:
    @app.cli.command("init-db")
    def init_db_command():
        """Cria/atualiza as tabelas do banco."""
        init_db()
        click.echo("Banco de dados inicializado.")

    @app.cli.command("create-admin")
    @click.option("--nome", prompt="Nome")
    @click.option("--email", prompt="Email")
    @click.password_option()
    def create_admin(nome, email, password):
        """Cria um usuário administrador."""
        if find_user(email):
            raise click.ClickException("Já existe um usuário com este email.")
        create_user(nome, email, hash_password(password), "admin")
        click.echo(f"Administrador {email} criado.")

    @app.cli.command("seed-demo")
    def seed_demo():
        """Popula o banco com dados de demonstração."""
        from seed import seed_demo as run_seed

        run_seed()
        click.echo("Dados de demonstração criados (admin@c2w.dev / senha: admin123).")


if __name__ == "__main__":
    application = create_app()
    application.run(
        host=os.environ.get("HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", "5000")),
        debug=application.config["DEBUG"],
    )
