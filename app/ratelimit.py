"""Limitador de tentativas de login em memória (mitiga força bruta — RNF01).

Janela deslizante por chave (IP + e-mail). Suficiente para o MVP de instância única;
em produção com vários workers, trocar o armazenamento por Redis/banco.
"""
import time
from collections import defaultdict, deque
from threading import Lock


class LimitadorDeTentativas:
    def __init__(self, maximo=5, janela_segundos=300):
        self.maximo = maximo
        self.janela = janela_segundos
        self._falhas = defaultdict(deque)
        self._trava = Lock()

    def _podar(self, chave, agora):
        fila = self._falhas[chave]
        while fila and agora - fila[0] > self.janela:
            fila.popleft()
        return fila

    def bloqueado(self, chave):
        with self._trava:
            return len(self._podar(chave, time.monotonic())) >= self.maximo

    def registrar_falha(self, chave):
        with self._trava:
            agora = time.monotonic()
            self._podar(chave, agora).append(agora)

    def limpar(self, chave):
        with self._trava:
            self._falhas.pop(chave, None)
