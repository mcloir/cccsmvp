"""Camada de persistência: único lugar com consultas ao banco (ORM => consultas parametrizadas)."""
from sqlalchemy import func

from .models import Atividade, Usuario, db


def listar_atividades(status=None, responsavel_id=None):
    consulta = Atividade.query
    if status:
        consulta = consulta.filter(Atividade.status == status)
    if responsavel_id:
        consulta = consulta.filter(Atividade.responsavel_id == responsavel_id)
    return consulta.order_by(Atividade.prazo.asc(), Atividade.id.asc()).all()


def obter_atividade(atividade_id):
    return db.session.get(Atividade, atividade_id)


def salvar(entidade):
    db.session.add(entidade)
    db.session.commit()
    return entidade


def excluir(entidade):
    db.session.delete(entidade)
    db.session.commit()


def usuarios_ativos():
    return Usuario.query.filter_by(ativo=True).order_by(Usuario.nome).all()


def obter_usuario_ativo(usuario_id):
    usuario = db.session.get(Usuario, usuario_id)
    return usuario if usuario and usuario.ativo else None


def existe_aberta_com_titulo(titulo, responsavel_id):
    """Detecta duplicidade: mesmo título (sem diferenciar maiúsculas) e responsável, ainda não concluída."""
    return db.session.query(
        Atividade.query.filter(
            func.lower(Atividade.titulo) == titulo.lower(),
            Atividade.responsavel_id == responsavel_id,
            Atividade.status != "concluida",
        ).exists()
    ).scalar()
