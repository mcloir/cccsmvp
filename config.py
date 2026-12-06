import os


class Config:
    SECRET_KEY = os.environ.get("JWT_SECRET", "dev-inseguro-troque-em-producao-0123456789")
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///gestao.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JWT_EXPIRA_MINUTOS = 30
    DEBUG = False
