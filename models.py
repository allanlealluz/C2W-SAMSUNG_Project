"""Camada de acesso ao banco de dados (SQLite).

Todas as queries usam parâmetros vinculados (?) para evitar SQL injection.
A conexão é criada uma vez por request e fechada no teardown do app.
"""
import sqlite3
from pathlib import Path

from flask import current_app, g


# ---------------------------------------------------------------------------
# Conexão
# ---------------------------------------------------------------------------
def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(exception=None) -> None:
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db() -> None:
    db = get_db()
    schema_path = Path(current_app.root_path) / "schema.sql"
    with open(schema_path, "r", encoding="utf-8") as schema_file:
        db.executescript(schema_file.read())
    _migrate_legacy_schema(db)
    db.commit()


def _migrate_legacy_schema(db: sqlite3.Connection) -> None:
    """Adequa bancos criados pela versão antiga do projeto."""
    colunas = [row[1] for row in db.execute("PRAGMA table_info(progresso_atividades)")]
    if "modulo_id" in colunas and "section_id" not in colunas:
        db.executescript(
            """
            ALTER TABLE progresso_atividades RENAME TO progresso_atividades_legacy;
            CREATE TABLE progresso_atividades (
                user_id INTEGER NOT NULL,
                section_id INTEGER NOT NULL,
                aula_id INTEGER NOT NULL,
                completou BOOLEAN NOT NULL DEFAULT 0,
                PRIMARY KEY (user_id, section_id, aula_id),
                FOREIGN KEY (user_id) REFERENCES usuarios(id) ON DELETE CASCADE,
                FOREIGN KEY (aula_id) REFERENCES aulas(id) ON DELETE CASCADE
            );
            INSERT OR IGNORE INTO progresso_atividades (user_id, section_id, aula_id, completou)
                SELECT user_id, modulo_id, aula_id, completou FROM progresso_atividades_legacy;
            DROP TABLE progresso_atividades_legacy;
            """
        )


# ---------------------------------------------------------------------------
# Usuários
# ---------------------------------------------------------------------------
def create_user(nome, email, senha_hash, tipo="aluno") -> int:
    db = get_db()
    cursor = db.execute(
        "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
        (nome, email, senha_hash, tipo),
    )
    db.commit()
    return cursor.lastrowid


def find_user(email):
    db = get_db()
    return db.execute(
        "SELECT * FROM usuarios WHERE email = ? COLLATE NOCASE", (email,)
    ).fetchone()


def find_user_by_id(user_id):
    db = get_db()
    return db.execute("SELECT * FROM usuarios WHERE id = ?", (user_id,)).fetchone()


def list_usuarios(include_admins=False):
    db = get_db()
    if include_admins:
        return db.execute("SELECT id, nome, email, tipo FROM usuarios ORDER BY nome").fetchall()
    return db.execute(
        "SELECT id, nome, email, tipo FROM usuarios WHERE tipo != 'admin' ORDER BY nome"
    ).fetchall()


def update_usuario_tipo(user_id, tipo) -> None:
    db = get_db()
    db.execute("UPDATE usuarios SET tipo = ? WHERE id = ?", (tipo, user_id))
    db.commit()


def delete_usuario(user_id) -> None:
    db = get_db()
    db.execute("DELETE FROM usuarios WHERE id = ?", (user_id,))
    db.commit()


def count_usuarios_por_tipo() -> dict:
    db = get_db()
    rows = db.execute("SELECT tipo, COUNT(*) AS total FROM usuarios GROUP BY tipo").fetchall()
    return {row["tipo"]: row["total"] for row in rows}


# ---------------------------------------------------------------------------
# Cursos, módulos e aulas
# ---------------------------------------------------------------------------
def get_cursos():
    return get_db().execute("SELECT * FROM cursos ORDER BY nome").fetchall()


def get_curso_by_id(curso_id):
    return get_db().execute("SELECT * FROM cursos WHERE id = ?", (curso_id,)).fetchone()


def create_curso(nome, descricao, imagem=None) -> int:
    db = get_db()
    cursor = db.execute(
        "INSERT INTO cursos (nome, descricao, imagem) VALUES (?, ?, ?)",
        (nome, descricao, imagem),
    )
    db.commit()
    return cursor.lastrowid


def update_curso(curso_id, nome, descricao) -> None:
    db = get_db()
    db.execute("UPDATE cursos SET nome = ?, descricao = ? WHERE id = ?", (nome, descricao, curso_id))
    db.commit()


def delete_curso(curso_id) -> None:
    db = get_db()
    db.execute("DELETE FROM cursos WHERE id = ?", (curso_id,))
    db.commit()


def get_modulos_by_curso_id(curso_id):
    return get_db().execute(
        "SELECT id, titulo, descricao, curso_id FROM modulos WHERE curso_id = ? ORDER BY id",
        (curso_id,),
    ).fetchall()


def criar_modulos(curso_id, titulo, descricao, professor_id) -> int:
    db = get_db()
    cursor = db.execute(
        "INSERT INTO modulos (curso_id, titulo, descricao, professor_id) VALUES (?, ?, ?, ?)",
        (curso_id, titulo, descricao, professor_id),
    )
    db.commit()
    return cursor.lastrowid


def get_aulas_por_modulo(modulo_id):
    return get_db().execute(
        "SELECT * FROM aulas WHERE modulo_id = ? ORDER BY id", (modulo_id,)
    ).fetchall()


def get_aula(aula_id):
    return get_db().execute("SELECT * FROM aulas WHERE id = ?", (aula_id,)).fetchone()


def criar_aula(modulo_id, curso_id, titulo, descricao, conteudo_nome, perguntas, arquivo):
    db = get_db()
    try:
        cursor = db.execute(
            """INSERT INTO aulas (modulo_id, curso_id, titulo, descricao, conteudo_nome, arquivo)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (modulo_id, curso_id, titulo, descricao, conteudo_nome, arquivo),
        )
        aula_id = cursor.lastrowid
        for pergunta in perguntas:
            pergunta = (pergunta or "").strip()
            if pergunta:
                db.execute("INSERT INTO perguntas (aula_id, texto) VALUES (?, ?)", (aula_id, pergunta))
        db.commit()
        return aula_id
    except sqlite3.Error:
        db.rollback()
        raise


def get_modulos_com_aulas(curso_id, user_id):
    """Monta a árvore módulo → aulas com o status de conclusão do aluno."""
    db = get_db()
    modulos = get_modulos_by_curso_id(curso_id)
    resultado = []
    for modulo in modulos:
        aulas = db.execute(
            """
            SELECT a.id, a.titulo, a.descricao,
                   CASE WHEN pa.concluida = 1 THEN 'Concluída' ELSE 'Não concluída' END AS status_conclusao
            FROM aulas a
            LEFT JOIN progresso_aulas pa ON a.id = pa.aula_id AND pa.user_id = ?
            WHERE a.modulo_id = ?
            ORDER BY a.id
            """,
            (user_id, modulo["id"]),
        ).fetchall()
        resultado.append({"modulo": modulo, "aulas": aulas})
    return resultado


# ---------------------------------------------------------------------------
# Matrículas
# ---------------------------------------------------------------------------
def get_cursos_inscritos(aluno_id):
    return get_db().execute(
        """
        SELECT c.id, c.nome, c.descricao, c.imagem
        FROM cursos c
        JOIN inscricoes i ON c.id = i.curso_id
        WHERE i.aluno_id = ?
        ORDER BY c.nome
        """,
        (aluno_id,),
    ).fetchall()


def get_cursos_disponiveis(aluno_id):
    return get_db().execute(
        """
        SELECT c.id, c.nome, c.descricao, c.imagem
        FROM cursos c
        LEFT JOIN inscricoes i ON c.id = i.curso_id AND i.aluno_id = ?
        WHERE i.id IS NULL
        ORDER BY c.nome
        """,
        (aluno_id,),
    ).fetchall()


def inscrever_aluno_curso(aluno_id, curso_id) -> str:
    db = get_db()
    if not get_curso_by_id(curso_id):
        return "inexistente"
    inscricao = db.execute(
        "SELECT 1 FROM inscricoes WHERE aluno_id = ? AND curso_id = ?", (aluno_id, curso_id)
    ).fetchone()
    if inscricao:
        return "inscrito"
    db.execute(
        "INSERT INTO inscricoes (aluno_id, curso_id) VALUES (?, ?)", (aluno_id, curso_id)
    )
    db.commit()
    return "sucesso"


# ---------------------------------------------------------------------------
# Perguntas e respostas
# ---------------------------------------------------------------------------
def get_perguntas_by_aula(aula_id):
    return get_db().execute(
        "SELECT id, texto FROM perguntas WHERE aula_id = ? ORDER BY id", (aula_id,)
    ).fetchall()


def get_pergunta_by_id(pergunta_id):
    return get_db().execute("SELECT * FROM perguntas WHERE id = ?", (pergunta_id,)).fetchone()


def get_respostas_aluno_aula(aluno_id, aula_id):
    return get_db().execute(
        "SELECT pergunta_id, resposta FROM respostas WHERE user_id = ? AND aula_id = ?",
        (aluno_id, aula_id),
    ).fetchall()


def resposta_existe(aluno_id, pergunta_id, aula_id) -> bool:
    return (
        get_db()
        .execute(
            "SELECT 1 FROM respostas WHERE user_id = ? AND pergunta_id = ? AND aula_id = ?",
            (aluno_id, pergunta_id, aula_id),
        )
        .fetchone()
        is not None
    )


def inserir_resposta(aluno_id, pergunta_id, resposta, aula_id) -> None:
    db = get_db()
    db.execute(
        "INSERT INTO respostas (user_id, pergunta_id, resposta, aula_id) VALUES (?, ?, ?, ?)",
        (aluno_id, pergunta_id, resposta, aula_id),
    )


def get_respostas_by_aula(aula_id):
    return get_db().execute(
        """
        SELECT r.id, r.user_id, u.nome, r.resposta, r.nota
        FROM respostas r
        JOIN usuarios u ON r.user_id = u.id
        WHERE r.aula_id = ?
        ORDER BY u.nome
        """,
        (aula_id,),
    ).fetchall()


def resp_aluno(aluno_id):
    return get_db().execute(
        "SELECT * FROM respostas WHERE user_id = ? ORDER BY id", (aluno_id,)
    ).fetchall()


def update_nota_resposta(resposta_id, nota) -> None:
    db = get_db()
    db.execute("UPDATE respostas SET nota = ? WHERE id = ?", (nota, resposta_id))
    db.commit()


# ---------------------------------------------------------------------------
# Progresso
# ---------------------------------------------------------------------------
def registrar_progresso_atividade(user_id, section_id, aula_id, completou=1) -> None:
    db = get_db()
    db.execute(
        """
        INSERT INTO progresso_atividades (user_id, section_id, aula_id, completou)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(user_id, section_id, aula_id) DO UPDATE SET completou = excluded.completou
        """,
        (user_id, section_id, aula_id, completou),
    )
    db.commit()


def atualizar_conclusao_aula(user_id, aula_id) -> bool:
    """Conclui a aula quando o conteúdo foi visto e todas as perguntas respondidas."""
    db = get_db()
    conteudo_visto = db.execute(
        """SELECT 1 FROM progresso_atividades
           WHERE user_id = ? AND aula_id = ? AND section_id = 1 AND completou = 1""",
        (user_id, aula_id),
    ).fetchone()
    total_perguntas = db.execute(
        "SELECT COUNT(*) FROM perguntas WHERE aula_id = ?", (aula_id,)
    ).fetchone()[0]
    respondidas = db.execute(
        "SELECT COUNT(DISTINCT pergunta_id) FROM respostas WHERE user_id = ? AND aula_id = ?",
        (user_id, aula_id),
    ).fetchone()[0]

    if conteudo_visto and respondidas >= total_perguntas:
        db.execute(
            """
            INSERT INTO progresso_aulas (user_id, aula_id, concluida) VALUES (?, ?, 1)
            ON CONFLICT(user_id, aula_id) DO UPDATE SET concluida = 1
            """,
            (user_id, aula_id),
        )
        db.commit()
        return True
    return False


def marcar_aula_concluida(user_id, aula_id) -> bool:
    db = get_db()
    if db.execute(
        "SELECT 1 FROM progresso_aulas WHERE user_id = ? AND aula_id = ? AND concluida = 1",
        (user_id, aula_id),
    ).fetchone():
        return False
    db.execute(
        """
        INSERT INTO progresso_aulas (user_id, aula_id, concluida) VALUES (?, ?, 1)
        ON CONFLICT(user_id, aula_id) DO UPDATE SET concluida = 1
        """,
        (user_id, aula_id),
    )
    db.commit()
    return True


def get_progresso_by_aula(aula_id):
    return get_db().execute(
        """
        SELECT u.nome, pa.concluida
        FROM progresso_aulas pa
        JOIN usuarios u ON pa.user_id = u.id
        WHERE pa.aula_id = ?
        ORDER BY u.nome
        """,
        (aula_id,),
    ).fetchall()


def get_progresso_aluno_detalhado(aluno_id) -> dict:
    """Estrutura de cursos → módulos → aulas usada na página de progresso."""
    db = get_db()
    resultado = {"cursos": {}}
    cursos = db.execute(
        """
        SELECT c.id, c.nome FROM cursos c
        JOIN inscricoes i ON i.curso_id = c.id
        WHERE i.aluno_id = ?
        ORDER BY c.nome
        """,
        (aluno_id,),
    ).fetchall()

    for curso in cursos:
        curso_data = {"modulos": {}, "media_curso": 0}
        modulos = db.execute(
            "SELECT id, titulo FROM modulos WHERE curso_id = ? ORDER BY id", (curso["id"],)
        ).fetchall()
        total_media_modulos = 0

        for modulo in modulos:
            modulo_data = {"aulas": {}, "media_modulo": 0}
            aulas = db.execute(
                "SELECT id, titulo FROM aulas WHERE modulo_id = ? ORDER BY id", (modulo["id"],)
            ).fetchall()
            total_media_aulas = 0

            for aula in aulas:
                progresso = db.execute(
                    """
                    SELECT pa.concluida, AVG(r.nota) AS nota
                    FROM progresso_aulas pa
                    LEFT JOIN respostas r ON r.aula_id = pa.aula_id AND r.user_id = pa.user_id
                    WHERE pa.aula_id = ? AND pa.user_id = ?
                    GROUP BY pa.user_id, pa.aula_id, pa.concluida
                    """,
                    (aula["id"], aluno_id),
                ).fetchone()
                nota = progresso["nota"] if progresso and progresso["nota"] is not None else 0
                concluida = "Concluída" if progresso and progresso["concluida"] else "Não concluída"
                modulo_data["aulas"][aula["titulo"]] = {"nota": round(nota, 2), "concluida": concluida}
                total_media_aulas += nota

            if aulas:
                modulo_data["media_modulo"] = round(total_media_aulas / len(aulas), 2)
            curso_data["modulos"][modulo["titulo"]] = modulo_data
            total_media_modulos += modulo_data["media_modulo"]

        if modulos:
            curso_data["media_curso"] = round(total_media_modulos / len(modulos), 2)
        resultado["cursos"][curso["nome"]] = curso_data

    return resultado


# ---------------------------------------------------------------------------
# Consultas para relatórios
# ---------------------------------------------------------------------------
def get_alunos():
    return get_db().execute(
        "SELECT * FROM usuarios WHERE tipo = 'aluno' ORDER BY nome"
    ).fetchall()


def get_student_scores():
    return get_db().execute(
        """
        SELECT r.user_id, u.nome, r.nota, pa.concluida, a.titulo
        FROM respostas r
        JOIN aulas a ON r.aula_id = a.id
        JOIN usuarios u ON r.user_id = u.id
        LEFT JOIN progresso_aulas pa ON pa.user_id = u.id AND pa.aula_id = a.id
        ORDER BY u.nome, a.id
        """
    ).fetchall()


def get_student_scores_by_module():
    return get_db().execute(
        """
        SELECT r.user_id, u.nome, r.nota,
               a.titulo AS aula_nome,
               m.titulo AS modulo_nome,
               c.nome AS curso_nome
        FROM respostas r
        JOIN aulas a ON r.aula_id = a.id
        JOIN modulos m ON a.modulo_id = m.id
        JOIN cursos c ON m.curso_id = c.id
        JOIN usuarios u ON r.user_id = u.id
        ORDER BY c.nome, m.titulo, a.titulo
        """
    ).fetchall()
