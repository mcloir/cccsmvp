from app.models import Usuario


def test_login_valido_retorna_token(client):
    r = client.post("/api/login", json={"email": "ricardo@xpto.example", "senha": "demo1234"})
    assert r.status_code == 200 and r.json["token"]
    assert "senha_hash" not in r.json["usuario"]


def test_login_senha_errada_e_email_inexistente_tem_mesma_resposta(client):
    a = client.post("/api/login", json={"email": "ricardo@xpto.example", "senha": "errada"})
    b = client.post("/api/login", json={"email": "ninguem@xpto.example", "senha": "demo1234"})
    assert a.status_code == b.status_code == 401
    assert a.json == b.json


def test_payload_sql_injection_no_login_e_bloqueado(client):
    r = client.post("/api/login", json={"email": "' OR '1'='1", "senha": "' OR '1'='1"})
    assert r.status_code == 401 and "token" not in r.json


def test_senha_armazenada_como_hash_e_nao_texto_puro(app):
    u = Usuario.query.filter_by(email="ricardo@xpto.example").one()
    assert u.senha_hash != "demo1234" and "demo1234" not in u.senha_hash


def test_endpoints_exigem_token(client):
    assert client.get("/api/atividades").status_code == 401
    assert client.get("/api/atividades", headers={"Authorization": "Bearer lixo"}).status_code == 401


def test_usuario_inativo_perde_acesso(client, coordenador, app):
    from app.models import db
    Usuario.query.filter_by(email="ricardo@xpto.example").one().ativo = False
    db.session.commit()
    assert client.get("/api/atividades", headers=coordenador).status_code == 401


def test_login_e_bloqueado_com_429_apos_tentativas_excessivas(client):
    for _ in range(5):
        assert client.post("/api/login", json={"email": "ricardo@xpto.example", "senha": "x"}).status_code == 401
    # Mesmo a senha correta fica bloqueada durante a janela (impede força bruta).
    r = client.post("/api/login", json={"email": "ricardo@xpto.example", "senha": "demo1234"})
    assert r.status_code == 429
    # Outro e-mail não é afetado.
    assert client.post("/api/login", json={"email": "ana@xpto.example", "senha": "demo1234"}).status_code == 200


def test_login_correto_zera_contador_de_falhas(client):
    for _ in range(4):
        client.post("/api/login", json={"email": "ricardo@xpto.example", "senha": "x"})
    assert client.post("/api/login", json={"email": "ricardo@xpto.example", "senha": "demo1234"}).status_code == 200
    for _ in range(4):
        assert client.post("/api/login", json={"email": "ricardo@xpto.example", "senha": "x"}).status_code == 401


def test_respostas_trazem_cabecalhos_de_seguranca(client):
    h = client.get("/").headers
    assert "default-src 'self'" in h["Content-Security-Policy"]
    assert h["X-Content-Type-Options"] == "nosniff" and h["X-Frame-Options"] == "DENY"


def test_acesso_academico_entrega_sessao_do_perfil_de_demonstracao(client):
    r = client.post("/api/acesso-academico")
    assert r.status_code == 200 and r.json["usuario"]["email"] == "ricardo@xpto.example"
    h = {"Authorization": "Bearer " + r.json["token"]}
    assert client.get("/api/atividades", headers=h).status_code == 200


def test_acesso_academico_pode_ser_desativado(app, client):
    app.config["ACESSO_ACADEMICO"] = False
    r = client.post("/api/acesso-academico")
    assert r.status_code == 403
    assert client.get("/api/atividades").status_code == 401  # sem token continua bloqueado


def test_acesso_academico_sem_perfil_retorna_503(app, client):
    app.config["ACESSO_ACADEMICO_EMAIL"] = "naoexiste@xpto.example"
    assert client.post("/api/acesso-academico").status_code == 503
