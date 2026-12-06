"""Camada de interface HTTP: só traduz requisição/resposta; regras ficam no service."""
from flask import Blueprint, g, jsonify, request

from .models import Usuario
from .security import gerar_token, login_obrigatorio, senha_confere

api = Blueprint("api", __name__)


@api.post("/login")
def login():
    dados = request.get_json(silent=True) or {}
    email = str(dados.get("email", "")).strip().lower()
    senha = str(dados.get("senha", ""))
    usuario = Usuario.query.filter_by(email=email, ativo=True).first()
    # Mesma mensagem para e-mail inexistente e senha errada (não revela contas).
    if usuario is None or not senha_confere(usuario.senha_hash, senha):
        return jsonify(erro="E-mail ou senha inválidos."), 401
    return jsonify(token=gerar_token(usuario), usuario=usuario.to_dict())


@api.get("/me")
@login_obrigatorio
def me():
    return jsonify(g.usuario.to_dict())
