"""Dados de demonstração para apresentar o projeto.

Execute com: flask --app app seed-demo
Cria usuários, cursos, módulos, aulas e respostas de exemplo.
"""
import random

from models import (
    create_curso,
    create_user,
    criar_aula,
    criar_modulos,
    find_user,
    get_db,
    get_perguntas_by_aula,
    inscrever_aluno_curso,
)
from security import hash_password


def seed_demo() -> None:
    if find_user("admin@c2w.dev"):
        print("Dados de demonstração já existem. Nada foi alterado.")
        return

    admin_id = create_user("Admin C2W", "admin@c2w.dev", hash_password("admin123"), "admin")
    professor_id = create_user("Prof. Ana Souza", "professor@c2w.dev", hash_password("prof123"), "professor")
    alunos = [
        create_user("Lucas Martins", "aluno@c2w.dev", hash_password("aluno123"), "aluno"),
        create_user("Beatriz Lima", "beatriz@c2w.dev", hash_password("aluno123"), "aluno"),
        create_user("Rafael Nunes", "rafael@c2w.dev", hash_password("aluno123"), "aluno"),
        create_user("Marina Alves", "marina@c2w.dev", hash_password("aluno123"), "aluno"),
    ]

    cursos = [
        ("Robótica", "Do primeiro circuito ao robô que anda sozinho."),
        ("Programação", "Lógica, Python e projetos práticos."),
        ("Eletrônica", "Componentes, sensores e montagem de circuitos."),
    ]

    rng = random.Random(42)
    db = get_db()

    for curso_nome, curso_descricao in cursos:
        curso_id = create_curso(curso_nome, curso_descricao)
        for aluno_id in alunos:
            inscrever_aluno_curso(aluno_id, curso_id)

        for modulo_num in range(1, 3):
            modulo_id = criar_modulos(
                curso_id,
                f"Módulo {modulo_num}: fundamentos",
                f"Conceitos essenciais de {curso_nome.lower()}.",
                professor_id,
            )
            for aula_num in range(1, 3):
                aula_id = criar_aula(
                    modulo_id,
                    curso_id,
                    f"Aula {aula_num}: prática guiada",
                    f"Uma atividade prática de {curso_nome.lower()}.",
                    "Resumo do conteúdo apresentado no material da aula.",
                    [
                        f"Explique com suas palavras o conceito {aula_num} desta aula.",
                        "Onde você usaria isso em um projeto real?",
                    ],
                    None,
                )
                perguntas = get_perguntas_by_aula(aula_id)
                for aluno_id in alunos:
                    for pergunta in perguntas:
                        nota = round(rng.uniform(4.5, 10), 1)
                        db.execute(
                            """INSERT INTO respostas (user_id, pergunta_id, resposta, nota, aula_id)
                               VALUES (?, ?, ?, ?, ?)""",
                            (
                                aluno_id,
                                pergunta["id"],
                                "Resposta de exemplo do aluno para a atividade.",
                                nota,
                                aula_id,
                            ),
                        )
                    db.execute(
                        """INSERT OR IGNORE INTO progresso_aulas (user_id, aula_id, concluida)
                           VALUES (?, ?, 1)""",
                        (aluno_id, aula_id),
                    )

    db.commit()
    print(f"Administrador criado com id {admin_id}.")
