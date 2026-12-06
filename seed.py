"""Popula o banco com dados FICTÍCIOS de demonstração (equipe da Construtora XPTO)."""
import os
from datetime import date, timedelta

from app import create_app
from app.models import Atividade, Usuario, db
from app.security import hash_senha

# Local: "demo1234". Em produção, defina DEMO_SENHA (nunca use a senha padrão em um site público).
SENHA_DEMO = os.environ.get("DEMO_SENHA", "demo1234")


def popular():
    if Usuario.query.first():
        print("Banco já populado; nada a fazer.")
        return
    equipe = [
        Usuario(nome="Ricardo Sardinha", email="ricardo@xpto.example", cargo="Coordenador de planejamento"),
        Usuario(nome="Marcos Silva", email="marcos@xpto.example", cargo="Engenheiro"),
        Usuario(nome="Ana Souza", email="ana@xpto.example", cargo="Arquiteta"),
        Usuario(nome="Bruno Lima", email="bruno@xpto.example", cargo="Analista de TI"),
    ]
    for u in equipe:
        u.senha_hash = hash_senha(SENHA_DEMO)
    db.session.add_all(equipe)
    db.session.flush()
    hoje = date.today()
    db.session.add_all([
        Atividade(titulo="Revisão Planta Bloco B", prazo=hoje + timedelta(days=7), status="pendente", responsavel_id=equipe[1].id),
        Atividade(titulo="Compatibilizar projeto hidráulico", prazo=hoje - timedelta(days=2), status="em_andamento", responsavel_id=equipe[2].id),
        Atividade(titulo="Backup do servidor de projetos", prazo=hoje - timedelta(days=5), status="concluida", responsavel_id=equipe[3].id),
    ])
    db.session.commit()
    print("Banco populado com usuários fictícios (ricardo@, marcos@, ana@, bruno@ xpto.example).")


if __name__ == "__main__":
    with create_app().app_context():
        popular()
