import os

from flask import Flask, jsonify

from config import Config

from .models import db
from .ratelimit import LimitadorDeTentativas


def create_app(config_override=None):
    app = Flask(__name__, static_folder="static", static_url_path="")
    app.config.from_object(Config)
    if config_override:
        app.config.update(config_override)

    db.init_app(app)
    app.extensions["limitador_login"] = LimitadorDeTentativas(
        app.config["LOGIN_MAX_TENTATIVAS"], app.config["LOGIN_JANELA_SEGUNDOS"]
    )

    from .routes import api

    app.register_blueprint(api, url_prefix="/api")

    @app.get("/")
    def index():
        return app.send_static_file("index.html")

    @app.after_request
    def cabecalhos_de_seguranca(resp):
        # CSP restritiva: só recursos do próprio domínio (defesa em profundidade contra XSS).
        resp.headers.setdefault("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'")
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        resp.headers.setdefault("Referrer-Policy", "no-referrer")
        return resp

    @app.errorhandler(404)
    def nao_encontrado(_):
        return jsonify(erro="Recurso não encontrado."), 404

    @app.errorhandler(500)
    def erro_interno(_):
        # Mensagem genérica: nenhum stack trace ou segredo no JSON (OWASP A05).
        return jsonify(erro="Erro interno do servidor."), 500

    with app.app_context():
        db.create_all()
        if app.config["AUTO_SEED"]:
            import seed

            if seed.SENHA_DEMO == "demo1234" and not app.testing:
                raise RuntimeError("Defina DEMO_SENHA: a senha padrão não pode ser usada com AUTO_SEED em produção.")
            seed.popular()
    return app
