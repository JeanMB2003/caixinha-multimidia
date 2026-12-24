"""O que o Quiron lembra entre uma chamada e outra: as ultimas falas, as luzes que mexeu e o que respondeu. Vale um dia e fica so na caixinha (pasta do servico), para um reinicio nao apagar."""
import json
import os
import re
import threading
import time

from busca import SEM_NET
from texto import plano

DIA, FALAS, FEITOS = 86400, 12, 30
SEGREDO = re.compile(r"\b(senhas?|pin|codigos?|cpf|rg|cart(?:ao|oes)|token|chave pix|pix)\b|\d(?:[ .-]?\d){5,}")      # isto nunca vai para o disco

MILHAR = re.compile(r"(?<![\d.,-])\d{1,3}(?:\.\d{3})+(?![\d-]|\.\d)")      # 66.783.440 habitantes; CPF tem o traco no fim


def _segredo(resposta):
    """O mesmo, na resposta: um numero grande escrito com pontos e populacao ou preco, nao segredo."""
    return SEGREDO.search(plano(MILHAR.sub("", resposta or "")))


class Memoria:
    def __init__(self, arquivo=None):
        self.arquivo, self.trava = arquivo, threading.RLock()
        self.ensaio = {}      # o que foi dito em ensaio: so na memoria do programa, e so outro ensaio ve
        self.papo, self.luzes, self.feitos = {}, [], []      # quem -> [(quando, frase, mensagens)]; [(quando, [(ref, dp)], ligar)]; [(quando, quem, frase, resposta)]
        try:
            with open(arquivo, encoding="utf8") as f:
                d = json.load(f)
            self.papo = {str(k): [(float(t), str(q), [m for m in ms if isinstance(m, dict)]) for t, q, ms in v] for k, v in d["papo"].items()}
            self.luzes = [(float(t), [tuple(map(str, i)) for i in ids], bool(liga)) for t, ids, liga in d["luzes"]]
            self.feitos = [(float(t), str(o), str(q), str(r)) for t, o, q, r in d["feitos"]]
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            self.papo, self.luzes, self.feitos = {}, [], []
        self._limpa()

    def _limpa(self):
        """Tira ensaios que versoes antigas guardaram (todo pedido de verdade tem o par em feitos, gravado no mesmo instante) e respostas de "nao tenho internet", que a IA repetia."""
        desde = self.feitos[0][0] if len(self.feitos) >= FEITOS else 0
        vale = lambda k, x: (x[0] < desde or any(q == k and abs(t - x[0]) < 5 for t, q, *_ in self.feitos)) and not any(m.get("role") == "assistant" and SEM_NET.search(plano(m.get("content") or "")) for m in x[2])
        papo = {k: [x for x in v if vale(k, x)] for k, v in self.papo.items()}
        if papo != self.papo:
            self.papo = papo; self._guarda()

    def _guarda(self):
        desde = time.time() - DIA
        self.papo = {k: v for k, x in self.papo.items() if (v := [y for y in x if y[0] > desde][-FALAS:])}
        self.luzes, self.feitos = [x for x in self.luzes if x[0] > desde][-FEITOS:], [x for x in self.feitos if x[0] > desde][-FEITOS:]
        if not self.arquivo:
            return
        try:
            with open(self.arquivo + ".novo", "w", encoding="utf8") as f:
                json.dump({"papo": self.papo, "luzes": self.luzes, "feitos": self.feitos}, f, ensure_ascii=False)
            os.replace(self.arquivo + ".novo", self.arquivo)
        except OSError as e:
            print("memoria", type(e).__name__, flush=True)

    def vence(self):
        """Tira do disco o que passou de um dia, mesmo que ninguem fale mais nada."""
        with self.trava:
            if self.papo or self.luzes or self.feitos:
                self._guarda()

    def mexeu(self, ids, ligar):
        if ids:
            with self.trava:
                self.luzes.append((time.time(), [tuple(i) for i in ids], ligar)); self._guarda()

    def falou(self, quem, frase, ms, ensaio=False):
        if SEGREDO.search(plano(frase)) or any((_segredo(m.get("content")) if m.get("role") == "assistant" else SEGREDO.search(plano(m.get("content") or ""))) for m in ms):
            return
        if ensaio:
            with self.trava:
                self.ensaio[quem] = [*[x for x in self.ensaio.get(quem, []) if x[1] != frase], (time.time(), frase, ms)][-FALAS:]
            return
        with self.trava:
            antes = self.falas(quem)
            if antes and antes[-1][1] == frase:      # a mesma frase de novo vale por uma
                antes = antes[:-1]
            self.papo[quem] = [*antes, (time.time(), frase, ms)]; self._guarda()

    def fez(self, quem, frase, resposta):
        if SEGREDO.search(plano(frase)) or _segredo(resposta):
            return
        with self.trava:
            self.feitos.append((time.time(), quem, frase[:200], resposta[:300])); self._guarda()

    def falas(self, quem, prazo=DIA, ensaio=False):
        desde = time.time() - prazo
        return [x for x in sorted(self.papo.get(quem, []) + (self.ensaio.get(quem, []) if ensaio else []), key=lambda x: x[0]) if x[0] > desde][-FALAS:]

    def das_luzes(self):
        """-> {"feitas": [([ids], ligar)], "acesas": as que ele acendeu e ainda nao apagou, "mexidas": as da ultima vez}"""
        desde, acesas = time.time() - DIA, {}
        feitas = [(ids, liga) for t, ids, liga in self.luzes if t > desde]
        for ids, liga in feitas:
            for i in ids:
                acesas.pop(i, None)
                if liga:
                    acesas[i] = 1
        return {"feitas": feitas, "acesas": list(acesas), "mexidas": feitas[-1][0] if feitas else []}

    def esquece(self):
        with self.trava:
            self.papo, self.luzes, self.feitos, self.ensaio = {}, [], [], {}; self._guarda()
