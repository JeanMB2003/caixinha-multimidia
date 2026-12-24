"""O objeto "lk" da tela. Guarda em links.json no mesmo formato da interface antiga (paginas de 24), que o app do Windows e a Web tambem mudam:
cada mudanca daqui rele o arquivo e mexe so no que a pessoa mexeu (multimidia/links_arq.py)."""
import os
import uuid
from urllib.parse import urlsplit

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

import links_arq
from partes.arquivos import VAR

ARQ = os.path.join(VAR, "links.json")
CAMPOS = ("id", "nome", "url", "glifo", "cor", "grupo", "w", "h")


def endereco(t):
    """O que a pessoa escreveu vira um endereco, ou "" se nao serve."""
    t = (t or "").strip()
    if not t or " " in t:
        return ""
    if "://" not in t:
        t = "https://" + t
    try:
        u = urlsplit(t)
        return t if u.scheme in ("http", "https") and u.hostname and ("." in u.hostname or u.hostname == "localhost") else ""
    except ValueError:
        return ""


class Links(QObject):
    mudou = Signal()

    def __init__(self, cx):
        super().__init__(cx)
        self._l, self._m = [], None
        self._ve()
        t = QTimer(self); t.timeout.connect(self._ve); t.start(3000)      # o app do Windows tambem grava

    def _ve(self):
        try:
            m = os.stat(ARQ).st_mtime_ns
        except OSError:
            m = 0
        if m == self._m:
            return
        try:
            l = [self._meu(s) for s in links_arq.lista(ARQ)]
        except (OSError, ValueError) as e:      # estragado: fica o que ja estava na tela
            print("links", repr(e), flush=True)
            return
        self._m = m
        if l != self._l:
            self._l = l
            self.mudou.emit()

    @staticmethod
    def _meu(s):
        return {k: s[k] for k in CAMPOS if s.get(k) not in (None, "")}

    def _salva(self, l):
        base = self._l
        try:
            self._l = [self._meu(s) for s in links_arq.muda(ARQ, lambda agora: links_arq.junta3(base, l, agora))]
        except (OSError, ValueError) as e:
            print("links", repr(e), flush=True)
        self._m = None      # a proxima olhada confere com o arquivo
        self.mudou.emit()

    @Slot("QVariantList")
    def guarda(self, l):
        self._salva([{k: (int(s[k]) if k in ("w", "h") else s[k]) for k in CAMPOS if s.get(k) not in (None, "")} for s in l])

    @Slot("QVariantMap", result=bool)
    def poe(self, s):
        """Novo (sem id) ou editado."""
        u = endereco(s.get("url"))
        if not u:
            return False
        s = {**s, "url": u, "nome": (s.get("nome") or "").strip() or links_arq.nome_de(u), "id": s.get("id") or uuid.uuid4().hex[:10]}
        tem = any(x["id"] == s["id"] for x in self._l)
        self.guarda([s if x["id"] == s["id"] else x for x in self._l] if tem else self._l + [s])
        return True

    @Slot(str)
    def tira(self, i):
        self._salva([x for x in self._l if x["id"] != i])

    @Slot(str, result=str)
    def arruma(self, t):
        return endereco(t)

    @Slot(str, result=str)
    def nomeDe(self, t):
        return links_arq.nome_de(endereco(t)) if endereco(t) else ""

    def acha(self, v):
        v = (v or "").strip().lower()
        return next((x for x in self._l if x["nome"].lower() == v), None) or next((x for x in self._l if v and v in x["nome"].lower()), None)

    itens = Property("QVariantList", lambda s: s._l, notify=mudou)
