"""O objeto "pq" da tela: a barra de pesquisa do Links e dos widgets. Junta links e apps da caixinha, o que ja foi buscado e as sugestoes
do Google ou do YouTube; conversa com a janela de resultados do Chromium (chromium/ponte.py). Guarda em busca.json."""
import threading
from urllib.parse import quote_plus, urlsplit

from PySide6.QtCore import Property, QObject, Qt, QTimer, Signal, Slot

from acoes.lista import limpa
from links.central import endereco
from partes import apps
from partes.arquivos import grava, le
from pesquisa import fala, rede
from pesquisa.conta import conta

ARQ = "busca.json"
ABAS = {"tudo": "", "imagens": "&udm=2", "noticias": "&tbm=nws", "videos": "&udm=7"}


class Pesquisa(QObject):
    mudou = Signal()
    guardou = Signal()
    videosMudou = Signal()
    vozMudou = Signal()
    nivelMudou = Signal()
    paginaMudou = Signal()
    escreveu = Signal(str)          # o que o microfone entendeu
    _na_tela = Signal(object)

    def __init__(self, cx, nav):
        super().__init__(cx)
        self.cx, self.nav = cx, nav
        d = le(ARQ, {})
        self._d = {"g": [], "y": [], "v": [], **{k: v for k, v in d.items() if isinstance(v, list)}}
        self._sug, self._net, self._pedido, self._n = [], [], ("", "g"), 0
        self._vid, self._vest, self._vn = [], "", 0
        self._voz, self._nivel, self._vz = "", 0.0, 0
        self._pag = {}
        self._na_tela.connect(lambda f: f(), Qt.QueuedConnection)
        nav.ouve("busca", self._pagina)
        nav.mudou.connect(self.paginaMudou)
        self._esp = QTimer(self, singleShot=True, interval=160)
        self._esp.timeout.connect(self._pergunta)

    # -- sugestoes
    @Slot(str, str)
    def sugere(self, t, qual):
        if self._pedido[1] != qual or not t.strip():
            self._net = []
        self._pedido = (t, qual)
        self._monta()
        self._esp.start() if t.strip() and not endereco(t) else self._esp.stop()

    def _pergunta(self):
        self._n += 1
        n, (t, qual) = self._n, self._pedido

        def f():
            try:
                l = rede.sugestoes(t.strip(), qual == "y")
            except Exception:
                return          # sem internet: ficam as daqui
            self._na_tela.emit(lambda: (setattr(self, "_net", l), self._monta()) if n == self._n and self._pedido[1] == qual else None)
        threading.Thread(target=f, daemon=True).start()

    def _monta(self):
        """Cada linha: k (o que faz), t, s (embaixo), i (icone), cor, v (valor), g (cartao)."""
        t, qual = self._pedido
        t = t.strip()
        s, l = limpa(t), []

        def poe(g, k, txt, i, v, sub="", cor=""):
            l.append({"g": g, "k": k, "t": txt, "s": sub, "i": i, "cor": cor, "v": v})
        if t and qual == "g":
            if r := conta(t):
                poe(0, "conta", r, "calculate", r, t + " =")
            u = endereco(t)
            if u and "." in t:
                poe(1, "abre", "Abrir " + t, "public", u, "Endereço")
                poe(1, "guarda", "Guardar no Links", "add_link", u)
            itens = [("abre", x["nome"], x.get("glifo") or "link", x["url"], "Seu link", x.get("cor") or "") for x in self.cx.lk.itens]
            itens += [("app", a["nome"], a.get("glifo") or "apps", a["id"], "App", a.get("cor") or "") for a in self.cx._apps]
            serve = [x for x in itens if limpa(x[1]).startswith(s)] + [x for x in itens if len(s) > 2 and " " + s in " " + limpa(x[1]) and not limpa(x[1]).startswith(s)]
            for x in serve[:3]:
                poe(2, *x)
        antes = [x for x in self._d[qual] if s in limpa(x)]
        if t:
            if not (qual == "g" and endereco(t) and "." in t):
                poe(3, "busca", t, "search", t)
            ja = {s}
            for i, x in [("history", x) for x in antes[:3]] + [("search", x) for x in self._net]:
                if limpa(x) not in ja and len(ja) < 7:
                    ja.add(limpa(x))
                    poe(3, "busca", x, i, x)
        else:
            for x in antes[:6]:
                poe(3, "busca", x, "history", x)
        if l != self._sug:
            self._sug = l
            self.mudou.emit()

    def _grava(self):
        grava(ARQ, self._d)
        self.guardou.emit()

    def lembra(self, q, qual):
        q = " ".join(q.split())[:120]
        if q:
            self._d[qual] = ([q] + [x for x in self._d[qual] if limpa(x) != limpa(q)])[:20]
            self._grava()

    @Slot(str, str)
    def esquece(self, q, qual):
        self._d[qual] = [x for x in self._d[qual] if x != q]
        self._grava()
        self._monta()

    @Slot()
    def esqueceTudo(self):
        self._d = {"g": [], "y": [], "v": []}
        self._grava()
        self._monta()

    # -- Google: a janela e do Chromium de verdade
    @Slot(str, str, result=str)
    def endereco(self, q, aba):
        self.lembra(q, "g")
        return "https://www.google.com/search?q=" + quote_plus(q.strip()) + "&hl=pt-BR" + ABAS.get(aba, "") + "&cxb=1"

    @Slot(str, result=bool)
    def abre(self, u):
        try:
            apps.lanca(apps.COMANDOS["chromium"] + ["--app=" + u])
            return True
        except OSError:
            return False

    @Slot(str, result=bool)
    def vai(self, u):
        return self.nav.manda("vai", u=u)

    @Slot(str)
    def resultados(self, u):
        self.nav.manda("resultados", u=u)

    @Slot()
    def volta(self):
        self.nav.manda("volta")

    def _pagina(self, m):
        u = m.get("u") or ""
        h = (urlsplit(u).hostname or "").removeprefix("www.")
        self._pag = {"u": u, "site": bool(m.get("site")), "nome": m.get("nome") or h, "host": h, "carrega": bool(m.get("carrega"))}
        self.paginaMudou.emit()

    # -- YouTube
    @Slot(str)
    def buscaVideos(self, q):
        q = q.strip()
        self._vn += 1
        n = self._vn
        self._vest = "buscando" if q else ""
        self._vid = []
        self.videosMudou.emit()
        if not q:
            return
        self.lembra(q, "y")

        def f():
            try:
                l = rede.videos(q)
                e = "" if l else "nada"
            except Exception as x:
                print("busca de videos:", type(x).__name__, flush=True)
                l, e = [], "erro"
            self._na_tela.emit(lambda: self._chegou(l, e) if n == self._vn else None)
        threading.Thread(target=f, daemon=True).start()

    def _chegou(self, l, e):
        self._vid, self._vest = l, e
        self.videosMudou.emit()

    @Slot(str)
    def lembraMusica(self, q):
        self.lembra(q, "y")

    @Slot("QVariantMap")
    def abreVideo(self, v):
        self._d["v"] = ([v] + [x for x in self._d["v"] if x.get("id") != v.get("id")])[:6]
        self._grava()
        self.cx.abre_link("https://www.youtube.com/watch?v=" + v["id"])

    # -- microfone: tocar de novo para
    @Slot()
    def fala(self):
        self._vz += 1
        n = self._vz
        if self._voz:
            return self._poe_voz("")
        self._poe_voz("ouvindo")

        def f():
            try:
                som = fala.ouve(lambda: n == self._vz, lambda v: self._na_tela.emit(lambda: self._poe_nivel(v)))
                if n != self._vz:
                    return
                self._na_tela.emit(lambda: self._poe_voz("pensando") if n == self._vz else None)
                t, e = (fala.escreve(som), "") if som else ("", "Não ouvi nada. Fale mais perto")
            except OSError:
                t, e = "", "O servidor de voz não respondeu"

            def fim():
                if n != self._vz:
                    return
                self._poe_voz("")
                if t:
                    self.escreveu.emit(t)
                else:
                    self.cx.aviso.emit(e or "Não entendi")
            self._na_tela.emit(fim)
        threading.Thread(target=f, daemon=True).start()

    @Slot()
    def cala(self):
        self._vz += 1
        self._poe_voz("")

    def _poe_voz(self, v):
        self._poe_nivel(0.0)
        if v != self._voz:
            self._voz = v
            self.vozMudou.emit()

    def _poe_nivel(self, v):
        if v != self._nivel:
            self._nivel = v
            self.nivelMudou.emit()

    escrevendo = Property(bool, lambda s: bool(s._pedido[0].strip()), notify=mudou)
    sug = Property("QVariantList", lambda s: s._sug, notify=mudou)
    recentes = Property("QVariantList", lambda s: s._d["g"], notify=guardou)
    recentesYt = Property("QVariantList", lambda s: s._d["y"], notify=guardou)
    vistos = Property("QVariantList", lambda s: s._d["v"], notify=guardou)
    videos = Property("QVariantList", lambda s: s._vid, notify=videosMudou)
    videosEstado = Property(str, lambda s: s._vest, notify=videosMudou)
    voz = Property(str, lambda s: s._voz, notify=vozMudou)
    nivel = Property(float, lambda s: s._nivel, notify=nivelMudou)
    pagina = Property("QVariantMap", lambda s: s._pag, notify=paginaMudou)
    ligado = Property(bool, lambda s: s.nav.ligado, notify=paginaMudou)
