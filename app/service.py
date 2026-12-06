"""Camada de regras de negócio: valida prazo/status/responsável e controla permissões."""
from datetime import date, datetime, timezone

from . import repository as repo
from .models import STATUS_VALIDOS, Atividade

CARGOS_GESTORES = ("coordenador", "analista de ti")


class ErroDeNegocio(Exception):
    def __init__(self, mensagem, codigo=400):
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.codigo = codigo


def _texto(valor, campo, obrigatorio, maximo):
    texto = " ".join(str(valor or "").split()) if campo != "descricao" else str(valor or "").strip()
    if obrigatorio and not texto:
        raise ErroDeNegocio(f"O campo '{campo}' é obrigatório.")
    if len(texto) > maximo:
        raise ErroDeNegocio(f"O campo '{campo}' excede {maximo} caracteres.")
    return texto


def _prazo(valor):
    try:
        return date.fromisoformat(str(valor))
    except ValueError:
        raise ErroDeNegocio("Prazo inválido. Use uma data válida (AAAA-MM-DD).")


def _responsavel(valor):
    try:
        usuario = repo.obter_usuario_ativo(int(valor))
    except (TypeError, ValueError):
        usuario = None
    if usuario is None:
        raise ErroDeNegocio("Responsável inexistente ou inativo.")
    return usuario


def pode_alterar(usuario, atividade):
    """RBAC: o responsável ou um gestor (coordenador / TI) pode alterar ou excluir."""
    if atividade.responsavel_id == usuario.id:
        return True
    return any(usuario.cargo.lower().startswith(c) for c in CARGOS_GESTORES)


def _carregar_com_permissao(usuario, atividade_id):
    atividade = repo.obter_atividade(atividade_id)
    if atividade is None:
        raise ErroDeNegocio("Atividade não encontrada.", 404)
    if not pode_alterar(usuario, atividade):
        raise ErroDeNegocio("Sem permissão para alterar esta atividade.", 403)
    return atividade


def _aplicar_status(atividade, status):
    if status not in STATUS_VALIDOS:
        raise ErroDeNegocio(f"Status inválido. Use: {', '.join(STATUS_VALIDOS)}.")
    atividade.status = status
    atividade.concluida_em = datetime.now(timezone.utc) if status == "concluida" else None


def listar(status=None, responsavel_id=None):
    if status and status not in STATUS_VALIDOS:
        raise ErroDeNegocio(f"Status inválido. Use: {', '.join(STATUS_VALIDOS)}.")
    return repo.listar_atividades(status, responsavel_id)


def criar(dados):
    prazo = _prazo(dados.get("prazo"))
    if prazo < date.today():
        raise ErroDeNegocio("O prazo não pode estar no passado.")
    atividade = Atividade(
        titulo=_texto(dados.get("titulo"), "titulo", True, 150),
        descricao=_texto(dados.get("descricao"), "descricao", False, 2000) or None,
        prazo=prazo,
        status="pendente",
        responsavel_id=_responsavel(dados.get("responsavel_id")).id,
    )
    return repo.salvar(atividade)


def atualizar(usuario, atividade_id, dados):
    atividade = _carregar_com_permissao(usuario, atividade_id)
    if "titulo" in dados:
        atividade.titulo = _texto(dados["titulo"], "titulo", True, 150)
    if "descricao" in dados:
        atividade.descricao = _texto(dados["descricao"], "descricao", False, 2000) or None
    if "prazo" in dados:
        atividade.prazo = _prazo(dados["prazo"])
    if "responsavel_id" in dados:
        atividade.responsavel_id = _responsavel(dados["responsavel_id"]).id
    if "status" in dados:
        _aplicar_status(atividade, dados["status"])
    return repo.salvar(atividade)


def excluir(usuario, atividade_id):
    repo.excluir(_carregar_com_permissao(usuario, atividade_id))


def resumo():
    todas = repo.listar_atividades()
    hoje = date.today()
    return {
        "total": len(todas),
        "pendente": sum(a.status == "pendente" for a in todas),
        "em_andamento": sum(a.status == "em_andamento" for a in todas),
        "concluida": sum(a.status == "concluida" for a in todas),
        "atrasadas": sum(a.status != "concluida" and a.prazo < hoje for a in todas),
    }


def equipe():
    return repo.usuarios_ativos()
