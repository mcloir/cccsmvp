from datetime import date, timedelta


def nova(client, headers, **extra):
    corpo = {"titulo": "Revisão Planta Bloco B", "prazo": (date.today() + timedelta(days=5)).isoformat(),
             "responsavel_id": 2, **extra}
    return client.post("/api/atividades", headers=headers, json=corpo)


def test_cria_atividade_retorna_201_e_status_pendente(client, engenheiro):
    r = nova(client, engenheiro)
    assert r.status_code == 201
    assert r.json["status"] == "pendente" and r.json["responsavel_nome"] == "Marcos Silva"


def test_criacao_valida_titulo_prazo_e_responsavel(client, engenheiro):
    assert nova(client, engenheiro, titulo="   ").status_code == 400
    assert nova(client, engenheiro, prazo="31/02/2027").status_code == 400
    assert nova(client, engenheiro, prazo="2020-01-01").status_code == 400  # passado
    assert nova(client, engenheiro, responsavel_id=999).status_code == 400


def test_html_no_titulo_e_guardado_como_texto_literal(client, engenheiro):
    r = nova(client, engenheiro, titulo="<script>alert(1)</script>")
    assert r.json["titulo"] == "<script>alert(1)</script>"  # escape fica a cargo do front (textContent)


def test_filtra_por_status_e_responsavel(client, engenheiro):
    por_status = client.get("/api/atividades?status=concluida", headers=engenheiro).json
    assert [a["titulo"] for a in por_status] == ["Backup do servidor de projetos"]
    por_resp = client.get("/api/atividades?responsavel_id=3", headers=engenheiro).json
    assert len(por_resp) == 1 and por_resp[0]["responsavel_nome"] == "Ana Souza"
    assert client.get("/api/atividades?status=invalido", headers=engenheiro).status_code == 400


def test_atualiza_status_e_registra_conclusao(client, engenheiro):
    r = client.put("/api/atividades/1", headers=engenheiro, json={"status": "concluida"})
    assert r.status_code == 200 and r.json["status"] == "concluida"
    assert client.put("/api/atividades/1", headers=engenheiro, json={"status": "xyz"}).status_code == 400


def test_edicao_de_atividade_alheia_sem_permissao_retorna_403(client, engenheiro):
    # atividade 2 pertence à Ana (arquiteta); Marcos é engenheiro, sem papel de gestão
    assert client.put("/api/atividades/2", headers=engenheiro, json={"status": "concluida"}).status_code == 403
    assert client.delete("/api/atividades/2", headers=engenheiro).status_code == 403


def test_coordenador_pode_alterar_atividade_de_outros(client, coordenador):
    assert client.put("/api/atividades/2", headers=coordenador, json={"status": "concluida"}).status_code == 200


def test_exclui_atividade_e_404_para_inexistente(client, coordenador):
    assert client.delete("/api/atividades/1", headers=coordenador).status_code == 204
    assert client.delete("/api/atividades/1", headers=coordenador).status_code == 404


def test_atrasada_nao_inclui_concluidas_e_resumo_conta_atrasos(client, engenheiro):
    lista = {a["id"]: a for a in client.get("/api/atividades", headers=engenheiro).json}
    assert lista[2]["atrasada"] is True       # em andamento, prazo vencido
    assert lista[3]["atrasada"] is False      # concluída, mesmo com prazo vencido
    resumo = client.get("/api/resumo", headers=engenheiro).json
    assert resumo == {"total": 3, "pendente": 1, "em_andamento": 1, "concluida": 1, "atrasadas": 1}


def test_erro_500_nao_vaza_detalhes(app, client, engenheiro, monkeypatch):
    app.config["PROPAGATE_EXCEPTIONS"] = False
    app.config["TESTING"] = False
    monkeypatch.setattr("app.service.listar", lambda *a, **k: 1 / 0)
    r = client.get("/api/atividades", headers=engenheiro)
    assert r.status_code == 500
    assert r.json == {"erro": "Erro interno do servidor."}


def test_atualiza_titulo_descricao_prazo_e_responsavel(client, coordenador):
    r = client.put("/api/atividades/1", headers=coordenador, json={
        "titulo": "Novo título", "descricao": "Detalhes", "prazo": "2030-01-15", "responsavel_id": 3})
    assert r.status_code == 200
    assert (r.json["titulo"], r.json["descricao"], r.json["prazo"], r.json["responsavel_id"]) == \
        ("Novo título", "Detalhes", "2030-01-15", 3)


def test_me_e_usuarios_retornam_dados_sem_hash(client, engenheiro):
    assert client.get("/api/me", headers=engenheiro).json["email"] == "marcos@xpto.example"
    equipe = client.get("/api/usuarios", headers=engenheiro).json
    assert len(equipe) == 4 and all("senha_hash" not in u for u in equipe)


def test_rota_inexistente_retorna_404_json(client):
    r = client.get("/api/nao-existe")
    assert r.status_code == 404 and r.json == {"erro": "Recurso não encontrado."}
