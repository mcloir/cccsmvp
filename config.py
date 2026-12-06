import os


class Config:
    SECRET_KEY = os.environ.get("JWT_SECRET", "dev-inseguro-troque-em-producao-0123456789")
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///gestao.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JWT_EXPIRA_MINUTOS = 30
    # Modo acadêmico: sem tela de login; o aviso "Ciente" abre uma sessão do perfil de demonstração.
    # Defina ACESSO_ACADEMICO=0 para exigir e-mail e senha (uso real).
    ACESSO_ACADEMICO = os.environ.get("ACESSO_ACADEMICO", "1") == "1"
    ACESSO_ACADEMICO_EMAIL = os.environ.get("ACESSO_ACADEMICO_EMAIL", "ricardo@xpto.example")
    LOGIN_MAX_TENTATIVAS = 5
    LOGIN_JANELA_SEGUNDOS = 300
    AUTO_SEED = os.environ.get("AUTO_SEED", "0") == "1"  # popula usuários de demonstração se o banco estiver vazio
    DEBUG = False
