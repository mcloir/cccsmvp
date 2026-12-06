"""Camada de dados: entidades normalizadas (usuarios 1---N atividades via FK)."""
from datetime import datetime, timezone

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

STATUS_VALIDOS = ("pendente", "em_andamento", "concluida")


def agora():
    return datetime.now(timezone.utc)


class Usuario(db.Model):
    __tablename__ = "usuarios"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    nome = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(160), nullable=False, unique=True)
    senha_hash = db.Column(db.String(255), nullable=False)
    cargo = db.Column(db.String(60), nullable=False)
    ativo = db.Column(db.Boolean, nullable=False, default=True)

    def to_dict(self):
        # Minimização (LGPD): nunca expõe senha_hash nem dados além do necessário.
        return {"id": self.id, "nome": self.nome, "email": self.email, "cargo": self.cargo}


class Atividade(db.Model):
    __tablename__ = "atividades"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    titulo = db.Column(db.String(150), nullable=False)
    descricao = db.Column(db.Text, nullable=True)
    prazo = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="pendente")
    responsavel_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=False)
    criada_em = db.Column(db.DateTime(timezone=True), nullable=False, default=agora)
    concluida_em = db.Column(db.DateTime(timezone=True), nullable=True)

    responsavel = db.relationship("Usuario")

    def to_dict(self):
        return {
            "id": self.id,
            "titulo": self.titulo,
            "descricao": self.descricao,
            "prazo": self.prazo.isoformat(),
            "status": self.status,
            "responsavel_id": self.responsavel_id,
            "responsavel_nome": self.responsavel.nome if self.responsavel else None,
            "atrasada": self.status != "concluida" and self.prazo < datetime.now().date(),
        }
