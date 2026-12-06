"""Testes UNITÁRIOS: componentes isolados, sem HTTP e sem banco."""
import pytest

from app import service
from app.ratelimit import LimitadorDeTentativas
from app.security import hash_senha, senha_confere
from app.service import ErroDeNegocio


def test_titulo_normaliza_espacos_e_rejeita_vazio():
    assert service._titulo("  Revisão   \n Bloco  B ") == "Revisão Bloco B"
    with pytest.raises(ErroDeNegocio):
        service._titulo("   ")


def test_titulo_e_descricao_respeitam_limites():
    with pytest.raises(ErroDeNegocio):
        service._titulo("x" * (service.LIMITE_TITULO + 1))
    with pytest.raises(ErroDeNegocio):
        service._descricao("x" * (service.LIMITE_DESCRICAO + 1))


def test_descricao_vazia_vira_none_e_preserva_quebra_de_linha():
    assert service._descricao("  ") is None
    assert service._descricao("linha1\nlinha2") == "linha1\nlinha2"


def test_prazo_aceita_iso_e_rejeita_data_impossivel():
    assert service._prazo("2026-12-25").day == 25
    with pytest.raises(ErroDeNegocio):
        service._prazo("2026-02-31")


def test_hash_de_senha_e_salgado_e_verificavel():
    a, b = hash_senha("segredo123"), hash_senha("segredo123")
    assert a != b                      # salt aleatório: mesmo texto, hashes diferentes
    assert senha_confere(a, "segredo123") and not senha_confere(a, "outra")


def test_limitador_bloqueia_no_limite_e_libera_apos_a_janela(monkeypatch):
    relogio = [1000.0]
    monkeypatch.setattr("app.ratelimit.time.monotonic", lambda: relogio[0])
    lim = LimitadorDeTentativas(maximo=3, janela_segundos=60)
    for _ in range(3):
        assert not lim.bloqueado("k")
        lim.registrar_falha("k")
    assert lim.bloqueado("k")
    relogio[0] += 61                   # janela expirou
    assert not lim.bloqueado("k")


def test_limitador_isola_chaves_e_limpar_zera():
    lim = LimitadorDeTentativas(maximo=1, janela_segundos=60)
    lim.registrar_falha("a")
    assert lim.bloqueado("a") and not lim.bloqueado("b")
    lim.limpar("a")
    assert not lim.bloqueado("a")
