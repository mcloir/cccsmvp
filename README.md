# cccsmvp — Sistema Web de Gestão de Atividades Internas (Construtora XPTO)

MVP da disciplina **Projeto de Software** (Experiências Práticas 1 e 2). Substitui o controle de tarefas em
planilhas e mensagens por um web app simples, com cadastro, filtro e acompanhamento de atividades em tempo real.
Conexão com o **ODS 8 — Trabalho Decente e Crescimento Econômico**.

## 🤖 Como este app foi feito

> **Este app foi feito com _vibe coding_, tendo como apoio o Claude Code (modelo Claude Sonnet 5.5, esforço médio).**
> O código, os testes e este README foram gerados em conversa com a IA a partir dos PDFs das atividades
> anteriores; o aluno definiu os requisitos, revisou e validou o resultado.

## Funcionalidades (requisitos das atividades anteriores)

| Requisito | Descrição | Onde |
|---|---|---|
| RF01 | Autenticação JWT (e-mail/senha na API; no modo acadêmico, aviso "Ciente" abre o perfil de demonstração) | `app/security.py`, `POST /api/login` |
| RF02 | Cadastro de atividade (título, prazo, responsável) → HTTP 201 | `POST /api/atividades` |
| RF03 | Atualizar status: `pendente`, `em_andamento`, `concluida` | `PUT /api/atividades/<id>` |
| RF04 | Filtrar por status e responsável (query params) | `GET /api/atividades?status=&responsavel_id=` |
| RNF01 | Hash de senha irreversível (scrypt/Werkzeug), JWT de 30 min | `app/security.py` |
| RNF02 | Validação no servidor, ORM (sem SQLi), escape de XSS no front, RBAC (403), erros genéricos | `service.py`, `app.js` |
| RNF04 | Contraste ≥ 4,5:1, foco visível, rótulos associados, alvos ≥ 44 px, status com ícone + texto + cor | `style.css`, `index.html` |

Fora do escopo (conforme o MVP): integração com ERPs, app móvel nativo, módulos financeiros.

## Arquitetura (monólito em camadas)

```
Interface Web (app/static)  →  Rotas HTTP (routes.py)  →  Service / regras (service.py)  →  Repository / SQL (repository.py)  →  Banco
```

Entidades normalizadas: `usuarios` 1 — N `atividades` (FK `responsavel_id`).

### Desvio em relação ao planejado

O planejamento previa Flutter Web + PostgreSQL (Supabase). Para este MVP, executável sem instalar o SDK do Flutter,
foi usado **Flask + SQLAlchemy + SQLite** com front-end em HTML/CSS/JS puro servido pela própria API. As camadas e o
modelo de dados são os mesmos; trocar para PostgreSQL exige apenas ajustar `DATABASE_URL`.

## Como executar

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python seed.py     # cria o banco com dados fictícios
.\.venv\Scripts\python run.py      # abre em http://127.0.0.1:5000
```

**Acesso acadêmico (padrão):** por finalidade acadêmica **não há tela de login**. Ao abrir o app aparece um aviso;
ao clicar em **Ciente**, o usuário entra com o perfil de demonstração (`ricardo@xpto.example`, coordenador) via
`POST /api/acesso-academico`. Os dados são fictícios.

Para exigir e-mail e senha (uso real), defina `ACESSO_ACADEMICO=0`; o endpoint passa a responder 403 e o login
por `POST /api/login` (JWT, hash, limite de tentativas) continua disponível na API. Senha dos usuários fictícios
no ambiente local: `demo1234` (em produção, `DEMO_SENHA`).

Configuração: o app lê as variáveis de ambiente `JWT_SECRET` e `DATABASE_URL` (veja `.env.example`).
Em ambientes reais, defina um `JWT_SECRET` longo e aleatório (ex.: `$env:JWT_SECRET = "..."` antes de `run.py`).

## Testes e integração contínua

```powershell
.\.venv\Scripts\python -m pytest -v
```

- **Unitários** (`tests/test_unitarios.py`): validadores do service, hash de senha e limitador de tentativas, isolados de HTTP e banco.
- **Integração** (`tests/test_auth.py`, `tests/test_atividades.py`): fluxo HTTP completo contra banco SQLite em memória — login, hash, SQL injection, 401/403/404/429, CRUD, filtros, resumo e erro 500 genérico.
- **Cobertura:** 99% (`pytest-cov`); o pipeline falha se ficar abaixo de 85% (`pytest.ini`).
- **CI:** `.github/workflows/ci.yml` (GitHub Actions) roda toda a suíte a cada push na `main` e a cada Pull Request.

## Deploy (Render) e monitoramento

**Publicação:** o arquivo `render.yaml` descreve o serviço (Render, plano gratuito, `gunicorn run:app`).
1. No Render: *New + > Blueprint* e conecte o repositório `mcloir/cccsmvp`.
2. Informe `DEMO_SENHA` (senha dos usuários fictícios de demonstração). `JWT_SECRET` é gerado automaticamente.
3. A cada push na `main` o Render refaz o deploy. A URL pública fica no painel do serviço.

> Plano gratuito: o serviço "dorme" sem tráfego (primeira resposta pode levar ~1 min) e o SQLite é efêmero
> (dados voltam ao estado de demonstração a cada novo deploy). Para uso real, usar PostgreSQL gerenciado.

**Monitoramento:** `GET /api/health` confere aplicação e banco (200 `{"status":"ok"}` ou 503). O workflow
`.github/workflows/monitor.yml` chama esse endpoint a cada 10 minutos; se não responder `ok`, o run fica
**vermelho (DOWN)** e o GitHub avisa por e-mail. Para ativar: *Settings > Secrets and variables > Actions >
Variables* e criar `PROD_URL` com a URL pública (ex.: `https://cccsmvp.onrender.com`).

## Convenção de commits

Mensagens semânticas: `feat:` funcionalidade, `fix:` correção, `docs:` documentação, `test:` testes.
