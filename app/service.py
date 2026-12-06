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


LIMITE_TITULO = 150
LIMITE_DESCRICAO = 2000


def _validar_tamanho(texto, campo, maximo):
    if len(texto) > maximo:
        raise ErroDeNegocio(f"O campo '{campo}' excede {maximo} caracteres.")
    return texto


def _titulo(valor):
    """Título obrigatório; espaços repetidos/quebras de linha são normalizados."""
    texto = " ".join(str(valor or "").split())
    if not texto:
        raise ErroDeNegocio("O campo 'titulo' é obrigatório.")
    return _validar_tamanho(texto, "titulo", LIMITE_TITULO)


def _descricao(valor):
    """Descrição opcional; preserva quebras de linha. Vazio vira None."""
    texto = _validar_tamanho(str(valor or "").strip(), "descricao", LIMITE_DESCRICAO)
    return texto or None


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


def _esta_atrasada(atividade):
    return atividade.status != "concluida" and atividade.prazo < date.today()


def listar(status=None, responsavel_id=None):
    if status == "atrasadas":  # filtro derivado: não é um status armazenado
        return [a for a in repo.listar_atividades(None, responsavel_id) if _esta_atrasada(a)]
    if status and status not in STATUS_VALIDOS:
        raise ErroDeNegocio(f"Status inválido. Use: {', '.join(STATUS_VALIDOS)}.")
    return repo.listar_atividades(status, responsavel_id)


def criar(dados):
    prazo = _prazo(dados.get("prazo"))
    if prazo < date.today():
        raise ErroDeNegocio("O prazo não pode estar no passado.")
    titulo = _titulo(dados.get("titulo"))
    responsavel = _responsavel(dados.get("responsavel_id"))
    if repo.existe_aberta_com_titulo(titulo, responsavel.id):
        raise ErroDeNegocio("Já existe uma atividade em aberto com este título para este responsável.", 409)
    atividade = Atividade(
        titulo=titulo,
        descricao=_descricao(dados.get("descricao")),
        prazo=prazo,
        status="pendente",
        responsavel_id=responsavel.id,
    )
    return repo.salvar(atividade)


def atualizar(usuario, atividade_id, dados):
    atividade = _carregar_com_permissao(usuario, atividade_id)
    if "titulo" in dados:
        atividade.titulo = _titulo(dados["titulo"])
    if "descricao" in dados:
        atividade.descricao = _descricao(dados["descricao"])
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
    return {
        "total": len(todas),
        "pendente": sum(a.status == "pendente" for a in todas),
        "em_andamento": sum(a.status == "em_andamento" for a in todas),
        "concluida": sum(a.status == "concluida" for a in todas),
        "atrasadas": sum(_esta_atrasada(a) for a in todas),
    }


def equipe():
    return repo.usuarios_ativos()
