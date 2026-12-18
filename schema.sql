-- Esquema do banco C2W (SQLite)
-- As tabelas usam IF NOT EXISTS: o script pode rodar quantas vezes for preciso.

CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
    senha TEXT NOT NULL,
    tipo TEXT NOT NULL DEFAULT 'aluno' CHECK (tipo IN ('aluno', 'professor', 'admin')),
    criado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS cursos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    descricao TEXT,
    imagem TEXT,
    criado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS inscricoes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    aluno_id INTEGER NOT NULL,
    curso_id INTEGER NOT NULL,
    data_inscricao TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (aluno_id, curso_id),
    FOREIGN KEY (aluno_id) REFERENCES usuarios(id) ON DELETE CASCADE,
    FOREIGN KEY (curso_id) REFERENCES cursos(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS modulos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    titulo TEXT NOT NULL,
    descricao TEXT,
    curso_id INTEGER,
    professor_id INTEGER,
    FOREIGN KEY (curso_id) REFERENCES cursos(id) ON DELETE CASCADE,
    FOREIGN KEY (professor_id) REFERENCES usuarios(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS aulas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    modulo_id INTEGER NOT NULL,
    curso_id INTEGER NOT NULL,
    titulo TEXT NOT NULL,
    descricao TEXT,
    conteudo_nome TEXT,
    arquivo TEXT,
    FOREIGN KEY (modulo_id) REFERENCES modulos(id) ON DELETE CASCADE,
    FOREIGN KEY (curso_id) REFERENCES cursos(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS perguntas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    aula_id INTEGER NOT NULL,
    texto TEXT NOT NULL,
    FOREIGN KEY (aula_id) REFERENCES aulas(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS respostas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    pergunta_id INTEGER NOT NULL,
    resposta TEXT NOT NULL,
    nota REAL,
    aula_id INTEGER NOT NULL,
    FOREIGN KEY (user_id) REFERENCES usuarios(id) ON DELETE CASCADE,
    FOREIGN KEY (pergunta_id) REFERENCES perguntas(id) ON DELETE CASCADE,
    FOREIGN KEY (aula_id) REFERENCES aulas(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS progresso_atividades (
    user_id INTEGER NOT NULL,
    section_id INTEGER NOT NULL,
    aula_id INTEGER NOT NULL,
    completou BOOLEAN NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, section_id, aula_id),
    FOREIGN KEY (user_id) REFERENCES usuarios(id) ON DELETE CASCADE,
    FOREIGN KEY (aula_id) REFERENCES aulas(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS progresso_aulas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    aula_id INTEGER NOT NULL,
    concluida BOOLEAN NOT NULL DEFAULT 0,
    UNIQUE (user_id, aula_id),
    FOREIGN KEY (user_id) REFERENCES usuarios(id) ON DELETE CASCADE,
    FOREIGN KEY (aula_id) REFERENCES aulas(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS progresso_cursos (
    user_id INTEGER NOT NULL,
    curso_id INTEGER NOT NULL,
    progresso REAL NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, curso_id),
    FOREIGN KEY (user_id) REFERENCES usuarios(id) ON DELETE CASCADE,
    FOREIGN KEY (curso_id) REFERENCES cursos(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_respostas_aula ON respostas(aula_id);
CREATE INDEX IF NOT EXISTS idx_respostas_user ON respostas(user_id);
CREATE INDEX IF NOT EXISTS idx_progresso_aulas_user ON progresso_aulas(user_id);
CREATE INDEX IF NOT EXISTS idx_progresso_aulas_aula ON progresso_aulas(aula_id);
CREATE INDEX IF NOT EXISTS idx_inscricoes_aluno ON inscricoes(aluno_id);
CREATE INDEX IF NOT EXISTS idx_modulos_curso ON modulos(curso_id);
CREATE INDEX IF NOT EXISTS idx_aulas_modulo ON aulas(modulo_id);
CREATE INDEX IF NOT EXISTS idx_perguntas_aula ON perguntas(aula_id);
