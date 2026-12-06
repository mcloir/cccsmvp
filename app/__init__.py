import os

from flask import Flask, jsonify

from config import Config

from .models import db


def create_app(config_override=None):
    app = Flask(__name__, static_folder="static", static_url_path="")
    app.config.from_object(Config)
    if config_override:
        app.config.update(config_override)

    db.init_app(app)

    from .routes import api

    app.register_blueprint(api, url_prefix="/api")

    @app.get("/")
    def index():
        return app.send_static_file("index.html")

    @app.errorhandler(404)
    def nao_encontrado(_):
        return jsonify(erro="Recurso não encontrado."), 404

    @app.errorhandler(500)
    def erro_interno(_):
        # Mensagem genérica: nenhum stack trace ou segredo no JSON (OWASP A05).
        return jsonify(erro="Erro interno do servidor."), 500

    with app.app_context():
        db.create_all()
    return app
