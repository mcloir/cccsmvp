"""Autenticação: hash de senha irreversível + JWT de expiração curta."""
from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt
from flask import current_app, g, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

from .models import Usuario, db


def hash_senha(senha: str) -> str:
    # scrypt com salt (Werkzeug): nunca texto puro, MD5 ou SHA-1.
    return generate_password_hash(senha)


def senha_confere(hash_armazenado: str, senha: str) -> bool:
    return check_password_hash(hash_armazenado, senha)


def gerar_token(usuario: Usuario) -> str:
    agora = datetime.now(timezone.utc)
    payload = {
        "sub": str(usuario.id),
        "cargo": usuario.cargo,
        "iat": agora,
        "exp": agora + timedelta(minutes=current_app.config["JWT_EXPIRA_MINUTOS"]),
    }
    return jwt.encode(payload, current_app.config["SECRET_KEY"], algorithm="HS256")


def login_obrigatorio(func):
    """Bloqueia (401) qualquer requisição sem token válido e usuário ativo."""

    @wraps(func)
    def wrapper(*args, **kwargs):
        cabecalho = request.headers.get("Authorization", "")
        if not cabecalho.startswith("Bearer "):
            return jsonify(erro="Autenticação necessária."), 401
        try:
            dados = jwt.decode(
                cabecalho[7:], current_app.config["SECRET_KEY"], algorithms=["HS256"]
            )
        except jwt.PyJWTError:
            return jsonify(erro="Token inválido ou expirado."), 401
        usuario = db.session.get(Usuario, int(dados["sub"]))
        if usuario is None or not usuario.ativo:
            return jsonify(erro="Token inválido ou expirado."), 401
        g.usuario = usuario
        return func(*args, **kwargs)

    return wrapper
