# C2W · Class to World

> Plataforma de ensino de robótica e programação que conecta alunos e professores — com acompanhamento de progresso e análise de desempenho usando IA.

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.0-000000?logo=flask&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-3-003B57?logo=sqlite&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-1.5-F7931E?logo=scikitlearn&logoColor=white)
![Tests](https://img.shields.io/badge/tests-12%20passing-12B76A)
![License](https://img.shields.io/badge/license-MIT-5B5BD6)

![C2W](logoC2W2.png)

## Visão geral

**C2W (Class to World)** é uma aplicação web full stack para o ensino de tecnologia. Professores criam cursos, módulos e aulas; alunos se inscrevem, estudam o material e respondem atividades; e o painel do professor transforma as notas em médias, previsões e agrupamentos de alunos com IA.

O projeto nasceu no **Samsung Innovation Campus** e foi estruturado para ser um produto real: autenticação com perfis, proteção CSRF, banco relacional, design system próprio, testes automatizados e documentação.

## Funcionalidades

### Aluno
- Cadastro e login (contas de professor são criadas pela administração).
- Dashboard com cursos inscritos e cursos disponíveis para inscrição.
- Aulas com conteúdo em texto e material de apoio (PDF, DOCX, TXT...).
- Atividades respondidas na própria página, com salvamento de progresso.
- Página de progresso com notas e status por curso, módulo e aula.

### Professor
- Criar módulos e aulas vinculados a cursos.
- Anexar material de apoio às aulas.
- Avaliar respostas dos alunos com notas de 0 a 10.
- Painel de feedbacks com respostas, médias por aula/módulo e previsões.
- Análise de desempenho com gráficos: clusters (KMeans), médias por módulo e ranking de alunos.

### Administrador
- Criar, editar e excluir cursos (com imagem de capa).
- Gerenciar usuários e alterar perfis.
- Cadastrar professores.

### Segurança
- Senhas com hash forte (`scrypt`, via Werkzeug) e compatibilidade com hashes antigos.
- Proteção **CSRF** em todos os formulários e requisições `fetch`.
- Autorização por perfil com decorators (`@role_required`).
- Todas as queries com parâmetros vinculados (`?`).
- Uploads com whitelist de extensões, nomes únicos e limite de 16 MB.
- Chaves e caminhos configuráveis por variáveis de ambiente.

## Stack

| Camada | Tecnologia |
|---|---|
| Backend | Python 3.11, Flask 3 |
| Banco de dados | SQLite (com foreign keys e índices) |
| IA / dados | scikit-learn, NumPy, Matplotlib |
| Frontend | Jinja2, HTML5, CSS3 (design system próprio), JavaScript |
| Testes | pytest |

## Como rodar

Pré-requisitos: **Python 3.10+** e `pip`.

```bash
# 1. Clone o repositório
git clone https://github.com/allanlealluz/C2W-SAMSUNG_Project.git
cd C2W-SAMSUNG_Project

# 2. Crie e ative o ambiente virtual
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # Linux / macOS

# 3. Instale as dependências
pip install -r requirements.txt

# 4. Rode a aplicação
python app.py
```

Acesse **http://127.0.0.1:5000**.

O banco `database.db` é criado automaticamente na primeira execução.

### Comandos úteis (CLI do Flask)

```bash
flask --app app init-db        # cria/atualiza as tabelas
flask --app app create-admin   # cria um administrador interativo
flask --app app seed-demo      # popula dados de demonstração
```

### Dados de demonstração

Depois de `flask --app app seed-demo`:

| Perfil | Email | Senha |
|---|---|---|
| Admin | `admin@c2w.dev` | `admin123` |
| Professor | `professor@c2w.dev` | `prof123` |
| Aluno | `aluno@c2w.dev` | `aluno123` |

## Configuração

As configurações ficam em `config.py` e podem ser sobrescritas por variáveis de ambiente (veja `.env.example`):

| Variável | Padrão | Descrição |
|---|---|---|
| `SECRET_KEY` | chave de dev | Assina a sessão. **Defina em produção.** |
| `DATABASE_PATH` | `database.db` | Caminho do banco SQLite. |
| `UPLOAD_FOLDER` | `static/uploads` | Onde ficam os arquivos enviados. |
| `FLASK_DEBUG` | `0` | `1` ativa o modo debug (apenas dev). |
| `SESSION_COOKIE_SECURE` | `0` | `1` quando estiver atrás de HTTPS. |

## Testes

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

A suíte cobre autenticação, perfis de acesso, CSRF, hash de senha e o fluxo de progresso/respostas do aluno.

## Arquitetura

```
.
├── app.py               # app factory, error handlers e CLI
├── config.py            # configuração por ambiente
├── models.py            # camada de acesso ao banco
├── security.py          # senhas, CSRF e uploads
├── decorators.py        # login_required / role_required
├── seed.py              # dados de demonstração
├── schema.sql           # esquema do banco
├── routes/
│   ├── auth_routes.py
│   ├── student_routes.py
│   ├── teacher_routes.py
│   └── admin_routes.py
├── templates/           # Jinja2 (base + páginas)
├── static/
│   ├── css/app.css      # design system
│   ├── js/app.js
│   └── img/
└── tests/
```

## Decisões técnicas

- **App factory** (`create_app`) para facilitar testes e diferentes configurações.
- **Blueprint por perfil**, mantendo as rotas organizadas por domínio.
- **Conexão por request** com `g` e fechamento no teardown do Flask.
- **Foreign keys habilitadas** no SQLite e `ON DELETE CASCADE` para não deixar dados órfãos.
- **CSS próprio** em vez de framework: um design system pequeno, responsivo e sem dependências de CDN.
- **Progresso derivado de fatos**: a aula é concluída quando o conteúdo foi visto e todas as perguntas foram respondidas.

## Limitações e próximos passos

- Adicionar migrações versionadas (ex.: Alembic) em vez do esquema idempotente.
- Enviar as senhas iniciais de professores por email em vez de cadastro manual.
- Ampliar a suíte com testes end-to-end de navegador.
- Internacionalização (PT/EN).

## Autor

**Allan Leal** · Lead Developer · [LinkedIn](https://br.linkedin.com/in/allan-leal-programmer)

Desenvolvido com o apoio do **Samsung Innovation Campus**.

## Licença

[MIT](LICENSE)
