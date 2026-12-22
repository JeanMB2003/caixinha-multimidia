"""O objeto "lk" da tela. Guarda em links.json no mesmo formato da interface antiga (paginas de 24), que o app do Windows tambem le."""
import os
import uuid
from urllib.parse import urlsplit

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from partes.arquivos import VAR, grava, le

ARQ, N = "links.json", 24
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


def nome_de(url):
    h = (urlsplit(url).hostname or "").removeprefix("www.")
    return h if h.replace(".", "").isdigit() else h.split(".")[0].capitalize()


class Links(QObject):
    mudou = Signal()

    def __init__(self, cx):
        super().__init__(cx)
        self._l, self._m = [], None
        self._ve()
        t = QTimer(self); t.timeout.connect(self._ve); t.start(3000)      # o app do Windows tambem grava

    def _ve(self):
        try:
            m = os.path.getmtime(os.path.join(VAR, ARQ))
        except OSError:
            m = 0
        if m == self._m:
            return
        self._m, l, ja = m, [], set()
        for s in (s for p in le(ARQ, {}).get("paginas", []) for s in p or []):
            if not s or not endereco(s.get("url")):
                continue
            s = {k: s[k] for k in CAMPOS if s.get(k) not in (None, "")}
            if not s.get("id") or s["id"] in ja:
                s["id"] = uuid.uuid4().hex[:10]
            ja.add(s["id"])
            s.setdefault("nome", nome_de(s["url"]))
            l.append(s)
        if l != self._l:
            self._l = l
            self.mudou.emit()

    def _salva(self, l):
        self._l = l
        pg = [l[i:i + N] for i in range(0, len(l), N)] or [[]]
        pg[-1] = pg[-1] + [None] * (N - len(pg[-1]))
        grava(ARQ, {**le(ARQ, {}), "paginas": pg})
        self._m = os.path.getmtime(os.path.join(VAR, ARQ))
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
        s = {**s, "url": u, "nome": (s.get("nome") or "").strip() or nome_de(u), "id": s.get("id") or uuid.uuid4().hex[:10]}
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
        return nome_de(endereco(t)) if endereco(t) else ""

    def acha(self, v):
        v = (v or "").strip().lower()
        return next((x for x in self._l if x["nome"].lower() == v), None) or next((x for x in self._l if v and v in x["nome"].lower()), None)

    itens = Property("QVariantList", lambda s: s._l, notify=mudou)
