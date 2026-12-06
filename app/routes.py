"""Camada de interface HTTP: só traduz requisição/resposta; regras ficam no service."""
from flask import Blueprint, current_app, g, jsonify, request
from sqlalchemy import text

from . import service
from .models import Usuario, db
from .security import gerar_token, login_obrigatorio, senha_confere

api = Blueprint("api", __name__)


@api.get("/health")
def health():
    """Verificação de saúde para monitoramento: confere se a aplicação e o banco respondem."""
    try:
        db.session.execute(text("SELECT 1"))
    except Exception:  # noqa: BLE001 - qualquer falha de banco = serviço indisponível
        return jsonify(status="indisponivel"), 503
    return jsonify(status="ok")


@api.post("/login")
def login():
    dados = request.get_json(silent=True) or {}
    email = str(dados.get("email", "")).strip().lower()
    senha = str(dados.get("senha", ""))
    chave = f"{request.remote_addr}|{email}"
    limitador = current_app.extensions["limitador_login"]
    if limitador.bloqueado(chave):
        return jsonify(erro="Muitas tentativas. Aguarde alguns minutos."), 429
    usuario = Usuario.query.filter_by(email=email, ativo=True).first()
    # Mesma mensagem para e-mail inexistente e senha errada (não revela contas).
    if usuario is None or not senha_confere(usuario.senha_hash, senha):
        limitador.registrar_falha(chave)
        return jsonify(erro="E-mail ou senha inválidos."), 401
    limitador.limpar(chave)
    return jsonify(token=gerar_token(usuario), usuario=usuario.to_dict())


@api.post("/acesso-academico")
def acesso_academico():
    """Sessão do perfil de demonstração, sem credenciais (finalidade acadêmica, dados fictícios)."""
    if not current_app.config["ACESSO_ACADEMICO"]:
        return jsonify(erro="Acesso acadêmico desativado. Use e-mail e senha."), 403
    usuario = Usuario.query.filter_by(email=current_app.config["ACESSO_ACADEMICO_EMAIL"], ativo=True).first()
    if usuario is None:
        return jsonify(erro="Perfil de demonstração indisponível."), 503
    return jsonify(token=gerar_token(usuario), usuario=usuario.to_dict())


@api.get("/me")
@login_obrigatorio
def me():
    return jsonify(g.usuario.to_dict())


def _serializar(atividade):
    dados = atividade.to_dict()
    dados["pode_alterar"] = service.pode_alterar(g.usuario, atividade)  # o front desabilita controles
    return dados


@api.errorhandler(service.ErroDeNegocio)
def erro_de_negocio(e):
    return jsonify(erro=e.mensagem), e.codigo


@api.get("/usuarios")
@login_obrigatorio
def usuarios():
    return jsonify([u.to_dict() for u in service.equipe()])


@api.get("/atividades")
@login_obrigatorio
def listar_atividades():
    responsavel = request.args.get("responsavel_id", type=int)
    atividades = service.listar(request.args.get("status") or None, responsavel)
    return jsonify([_serializar(a) for a in atividades])


@api.post("/atividades")
@login_obrigatorio
def criar_atividade():
    atividade = service.criar(request.get_json(silent=True) or {})
    return jsonify(_serializar(atividade)), 201


@api.put("/atividades/<int:atividade_id>")
@login_obrigatorio
def atualizar_atividade(atividade_id):
    atividade = service.atualizar(g.usuario, atividade_id, request.get_json(silent=True) or {})
    return jsonify(_serializar(atividade))


@api.delete("/atividades/<int:atividade_id>")
@login_obrigatorio
def excluir_atividade(atividade_id):
    service.excluir(g.usuario, atividade_id)
    return "", 204


@api.get("/resumo")
@login_obrigatorio
def resumo():
    return jsonify(service.resumo())
