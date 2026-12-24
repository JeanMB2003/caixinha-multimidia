"""As frases que o Quiron nao entendeu ou nao conseguiu fazer, para a pessoa ver no app e para consertar depois. Com o sim do usuario em 23/12/2026.
So o texto, so aqui na caixinha, por 7 dias. Nunca vai para o registro do sistema nem para fora."""
import json
import os
import threading
import time

from memoria import SEGREDO
from texto import plano

DIAS, MAXIMO = 7 * 86400, 100


class Tropecos:
    def __init__(self, arquivo=None):
        self.arquivo, self.trava, self.lista = arquivo, threading.RLock(), []
        try:
            with open(arquivo, encoding="utf8") as f:
                self.lista = [{"hora": float(x["hora"]), **{k: str(x[k]) for k in ("origem", "frase", "resposta", "motivo")}} for x in json.load(f)]
        except (OSError, ValueError, KeyError, TypeError):
            self.lista = []
        self.vence()

    def _guarda(self):
        self.lista = [x for x in self.lista if x["hora"] > time.time() - DIAS][-MAXIMO:]
        if not self.arquivo:
            return True
        try:
            with open(os.open(self.arquivo + ".novo", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf8") as f:
                json.dump(self.lista, f, ensure_ascii=False)
            os.replace(self.arquivo + ".novo", self.arquivo)
            return True
        except OSError as e:
            print("tropecos", type(e).__name__, flush=True)
            return False

    def vence(self):
        with self.trava:
            if self.lista:
                self._guarda()

    def anota(self, origem, frase, resposta, motivo):
        if not frase.strip() or SEGREDO.search(plano(frase)) or SEGREDO.search(plano(resposta)):
            return
        with self.trava:
            self.lista.append({"hora": time.time(), "origem": origem, "frase": frase[:200], "resposta": resposta[:200], "motivo": motivo}); self._guarda()

    def apaga(self):
        with self.trava:
            antes, self.lista = self.lista, []
            if not self._guarda():
                self.lista = antes
