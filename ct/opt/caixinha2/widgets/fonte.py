"""Uma leitura que so acontece quando algum widget pede, sempre fora da linha que desenha."""
import json
import os
import threading
import time

from partes.arquivos import RUN


def lembra(nome, vazio):
    """O que estava na tela antes de reiniciar a interface: o widget ja abre cheio e a leitura nova so corrige (some ao desligar)."""
    try:
        with open(f"{RUN}/w-{nome}.json") as f:
            v = json.load(f)
        return v if type(v) is type(vazio) else vazio
    except (OSError, ValueError):
        return vazio


def anota(nome, v):
    try:
        p = f"{RUN}/w-{nome}.json"
        with open(os.open(p + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
            json.dump(v, f)
        os.replace(p + ".tmp", p)
    except (OSError, TypeError) as e:
        print("widget guarda:", nome, type(e).__name__, flush=True)


class Fonte:
    def __init__(self, nome, le, entrega, idade, vazio):
        self.nome, self._le, self._entrega, self.idade = nome, le, entrega, idade
        self.valor, self._ult, self._lendo = lembra(nome, vazio), 0, False

    def pede(self, ja=False):
        """Varios widgets iguais na tela pedem juntos: le uma vez so."""
        if self._lendo or (not ja and time.monotonic() - self._ult < self.idade):
            return
        self._lendo = True
        threading.Thread(target=self._corre, daemon=True).start()

    def _corre(self):
        try:
            v = self._le()
        except Exception as e:
            print("widget", self.nome, type(e).__name__, flush=True)
            v = None
        self._entrega(lambda: self._chegou(v))

    def _chegou(self, v):
        self._lendo, self._ult = False, time.monotonic()
        if v is not None and v != self.valor:
            self.valor = v
            anota(self.nome, v)
            return self.nome
        return None
