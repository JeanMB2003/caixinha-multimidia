"""O objeto "arq" da tela: em que pasta esta, o que foi escolhido, copiar, mover, apagar e recuperar.
O disco e lido em outra linha; aqui so chega o resultado."""
import json
import os
import threading
import unicodedata

from gi.repository import Gio
from PySide6.QtCore import Property, QObject, Qt, QTimer, QUrl, Signal, Slot

from arquivos import abrir, disco, espaco, lixeira, tarefas
from arquivos.capas import Capas
from partes.arquivos import grava, le


def simples(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


class Arquivos(QObject):
    mudou = Signal()            # a lista ou o lugar
    lixoMudou = Signal()
    inicioMudou = Signal()
    tarefaMudou = Signal()
    prancha = Signal()          # o que esta na mao para colar
    capaPronta = Signal(str, str)
    pedeFoto = Signal(str)
    pedeVideo = Signal(str)
    pedeMusica = Signal(str)
    pergunta = Signal(str)      # nomes que ja existem no destino
    podeDesfazer = Signal(str)
    aviso = Signal(str)
    _na_tela = Signal(object)

    def __init__(self, cx):
        super().__init__(cx)
        self.cx = cx
        self._na_tela.connect(lambda f: f(), Qt.QueuedConnection)
        self._lugar, self._hist, self._itens, self._lendo, self._n = "inicio", [], [], False, 0
        self._pref = {"ordem": "nome", "grade": False, "fixos": [], **le("arquivos.json", {})}
        self._inicio, self._mapa, self._mao, self._tarefa, self._job = {"recentes": [], "discos": []}, {}, None, None, None
        self._lixos = []
        self._ultimos, self._lixo, self._mon, self._monlx = [], 0, None, None
        self.capas = Capas(lambda r: self._na_tela.emit(lambda: self._capa(r)))
        self._junta = QTimer(self, singleShot=True, interval=400)
        self._junta.timeout.connect(self.atualiza)
        self._lxt = QTimer(self, singleShot=True, interval=300)
        self._lxt.timeout.connect(self._ve_lixo)
        QTimer.singleShot(4000, self._cuida)

    def _fora(self, f, depois):
        """f roda fora da tela; depois(resultado) roda nela."""
        def g():
            try:
                r = f()
            except Exception as e:
                print("arquivos:", type(e).__name__, flush=True)
                r = e
            self._na_tela.emit(lambda: depois(r))
        threading.Thread(target=g, daemon=True).start()

    # -- lixeira de olho aberto: o Dolphin e outros apps tambem usam
    def _cuida(self):
        def f():
            for k in disco.PASTAS:
                disco.pasta(k)
            os.makedirs(lixeira._da(disco.CASA) + "/files", mode=0o700, exist_ok=True)
            lixeira.velhos()
        self._fora(f, lambda _r: self._vigia_lixo())
        t = QTimer(self); t.timeout.connect(lambda: self._fora(lixeira.velhos, lambda _r: self._ve_lixo())); t.start(6 * 3600 * 1000)

    def _vigia_lixo(self):
        self._monlx = self._olha(lixeira._da(disco.CASA) + "/files", lambda: self._lxt.start())
        self._ve_lixo()

    def _ve_lixo(self):
        def poe(l):
            if not isinstance(l, Exception) and l != self._lixos:
                self._lixos = l
                self.lixoMudou.emit()
        self._fora(lixeira.itens, poe)
        n = lixeira.conta()
        if n != self._lixo:
            self._lixo = n
            self.lixoMudou.emit()
            if self._lugar == "lixeira":
                self.atualiza()

    @staticmethod
    def _olha(p, f):
        try:
            m = Gio.File.new_for_path(p).monitor_directory(Gio.FileMonitorFlags.WATCH_MOVES, None)
            m.connect("changed", lambda *_a: f())
            return m
        except Exception:
            return None

    # -- onde esta
    @Slot(str)
    def vai(self, lugar):
        lugar = disco.PASTAS.get(lugar) and disco.pasta(lugar) or lugar or "inicio"
        if lugar == "memoria":
            lugar = disco.CASA
        if lugar != self._lugar:
            self._hist = (self._hist + [self._lugar])[-40:] if lugar != "inicio" else []
        self._abre(lugar)

    @Slot(result=bool)
    def volta(self):
        if self._lugar == "inicio":
            return False
        self._abre(self._hist.pop() if self._hist else "inicio")
        return True

    @Slot()
    def sobe(self):
        """Para a pasta de cima (o caminho no alto)."""
        self.vai(os.path.dirname(self._lugar) if self._lugar.startswith("/") and self._lugar not in disco.raizes() else "inicio")

    def _abre(self, lugar):
        if lugar != self._lugar:
            self._itens = []
        self._lugar = lugar
        if self._mon:
            self._mon.cancel()
        self._mon = self._olha(lugar, lambda: self._junta.start()) if lugar.startswith("/") else None
        self.mudou.emit()
        self.atualiza()

    def _le(self, l):
        if l.startswith("/"):
            if not disco.raiz_de(l):
                raise PermissionError
            return sorted(disco.lista(l), key=disco.ORDENS[self._pref["ordem"]])
        if l == "lixeira":
            return lixeira.itens()
        if l == "grandes":
            return espaco.grandes()
        if l == "repetidos":
            return espaco.repetidos()
        if l == "fixos":
            return [f for f in map(disco.ficha, self._pref["fixos"]) if f]
        if l.startswith("tipo:"):
            r = [disco.ficha(p, st) for p, st in disco.anda() if disco.tipo(p) == l[5:]]
            return sorted((f for f in r if f), key=lambda f: -f["m"])
        if l.startswith("busca:"):
            q, r = simples(l[6:]).split(), []
            for raiz in disco.raizes():
                for b, ds, fs in os.walk(raiz):
                    ds[:] = [d for d in ds if not d.startswith(".")]
                    r += [f for f in (disco.ficha(os.path.join(b, n)) for n in ds + fs if not n.startswith(".") and all(x in simples(n) for x in q)) if f]
                    if len(r) > 300:
                        return r
            return sorted(r, key=disco.ORDENS["nome"])
        return []

    @Slot()
    def atualiza(self):
        l = self._lugar
        self._n += 1
        n = self._n
        if l == "inicio":
            return self._le_inicio()
        if l == "armazem":
            return self._fora(espaco.mapa, self._poe_mapa)
        self._lendo = True

        def depois(r):
            if n != self._n:
                return
            self._lendo = False
            if isinstance(r, Exception):
                self._itens = []
                self.aviso.emit("Não consegui abrir essa pasta")
            else:
                self._itens = r
            self.mudou.emit()
        self._fora(lambda: self._le(l), depois)

    def _poe_mapa(self, r):
        self._mapa = {} if isinstance(r, Exception) else r
        self.mudou.emit()

    def _le_inicio(self):
        def f():
            import heapq
            rec = heapq.nlargest(12, ((st.st_mtime, p) for p, st in disco.anda() if disco.tipo(p) != "arq"))
            return {"recentes": [x for x in (disco.ficha(p) for _m, p in rec) if x], "discos": espaco.discos()}

        def depois(r):
            if not isinstance(r, Exception) and r != self._inicio:
                self._inicio = r
                self.inicioMudou.emit()
        self._fora(f, depois)

    # -- gostos
    def _guarda(self, **k):
        self._pref.update(k)
        grava("arquivos.json", self._pref)
        self.mudou.emit()

    @Slot(str)
    def poeOrdem(self, o):
        if o in disco.ORDENS:
            self._guarda(ordem=o)
            self.atualiza()

    @Slot(bool)
    def poeGrade(self, g):
        self._guarda(grade=g)

    @Slot("QVariantList")
    def fixa(self, l):
        """Fixa os que ainda nao estao; se todos ja estavam, solta."""
        f = self._pref["fixos"]
        novos = [p for p in l if p not in f]
        self._guarda(fixos=f + novos if novos else [p for p in f if p not in l])
        self.aviso.emit("Nos favoritos" if novos else "Saiu dos favoritos")
        if self._lugar == "fixos":
            self.atualiza()

    # -- capas e duracao
    def _capa(self, r):
        self.capaPronta.emit(r["p"], json.dumps({"img": QUrl.fromLocalFile(r["img"]).toString() if r.get("img") else "", "d": r.get("d", 0)}))

    @Slot(str, result=str)
    def capa(self, p):
        r = self.capas.pede(p)
        return json.dumps({"img": QUrl.fromLocalFile(r["img"]).toString() if r.get("img") else "", "d": r.get("d", 0)}) if r else ""

    @Slot(str, result=str)
    def url(self, p):
        return QUrl.fromLocalFile(p).toString()

    # -- mexer
    @Slot(str, result=bool)
    def novaPasta(self, nome):
        n = nome.strip()
        base = self._lugar if self._lugar.startswith("/") else disco.CASA
        if not self._nome_bom(n):
            return False
        try:
            os.mkdir(os.path.join(base, n))
        except FileExistsError:
            self.aviso.emit("Já existe uma pasta com esse nome")
            return False
        except OSError:
            self.aviso.emit("Não consegui criar a pasta aqui")
            return False
        self.vai(base) if base != self._lugar else self.atualiza()
        return True

    def _nome_bom(self, n):
        if not n or "/" in n or n.startswith(".") or len(n.encode()) > 240:
            self.aviso.emit("Esse nome não serve")
            return False
        return True

    @Slot(str, str, result=bool)
    def renomeia(self, p, nome):
        n = nome.strip()
        if not self._nome_bom(n):
            return False
        para = os.path.join(os.path.dirname(p), n)
        if para == p:
            return True
        if not disco.pode_mexer(p):
            self.aviso.emit("Essa pasta é da caixinha e não muda de nome")
            return False
        if os.path.lexists(para):
            self.aviso.emit("Já existe outro com esse nome")
            return False
        try:
            os.rename(p, para)
        except OSError:
            self.aviso.emit("Não consegui mudar o nome")
            return False
        if p in self._pref["fixos"]:
            self._guarda(fixos=[para if x == p else x for x in self._pref["fixos"]])
        self.atualiza()
        return True

    @Slot("QVariantList")
    def apaga(self, l):
        def f():
            foi, erro = [], ""
            for p in l:
                try:
                    foi.append(lixeira.joga(p))
                except OSError as e:
                    erro = e.strerror or str(e)
            return foi, erro

        def depois(r):
            if isinstance(r, Exception):
                return self.aviso.emit("Não consegui apagar")
            foi, erro = r
            self._ultimos = foi
            if foi:
                self.podeDesfazer.emit("Foi para a lixeira" if len(foi) == 1 else f"{len(foi)} itens foram para a lixeira")
            if erro:
                self.aviso.emit("Não apaguei: " + erro)
            self.atualiza()
            self._ve_lixo()
        self._fora(f, depois)

    @Slot()
    def desfaz(self):
        l, self._ultimos = self._ultimos, []
        self.recupera(l)

    @Slot("QVariantList")
    def recupera(self, l):
        def f():
            return [lixeira.recupera(p) for p in l]

        def depois(r):
            self.aviso.emit("Não consegui recuperar tudo" if isinstance(r, Exception) else "Voltou para " + (os.path.basename(os.path.dirname(r[0])) if len(r) == 1 and os.path.dirname(r[0]) != disco.CASA else "o lugar"))
            self.atualiza()
            self._ve_lixo()
        if l:
            self._fora(f, depois)

    @Slot()
    def esvazia(self):
        def depois(r):
            self._ultimos = []
            self.aviso.emit("Não consegui apagar tudo" if r else "Lixeira vazia")
            self.atualiza()
            self._ve_lixo()
        self._fora(lixeira.esvazia, depois)

    @Slot("QVariantList")
    def someDeVez(self, l):
        self._fora(lambda: lixeira.esvazia(set(l)), lambda _r: (self.atualiza(), self._ve_lixo()))

    # -- copiar e mover: pega aqui, cola la
    @Slot("QVariantList", bool)
    def pega(self, l, mover):
        if mover and not all(disco.pode_mexer(p) for p in l):
            return self.aviso.emit("As pastas principais da caixinha não saem do lugar")
        self._mao = {"l": list(l), "mover": mover}
        self.prancha.emit()

    @Slot()
    def larga(self):
        self._mao = None
        self.prancha.emit()

    @Slot(str)
    def cola(self, como):
        """como: "" pergunta se ja existir algum igual; "troca" (o velho vai para a lixeira); "dois" fica com os dois."""
        if not self._mao or self._job or not self._lugar.startswith("/"):
            return
        l, para = [p for p in self._mao["l"] if os.path.lexists(p)], self._lugar
        c = tarefas.conflitos(l, para)
        if c and not como:
            return self.pergunta.emit(c[0] if len(c) == 1 else f"{len(c)} itens")
        mover = self._mao["mover"]
        self._tarefa = {"nome": "", "mover": mover, "parte": 0}
        self.larga()
        self.tarefaMudou.emit()
        self._job = tarefas.Tarefa(l, para, mover, como == "troca", lambda d: self._na_tela.emit(lambda: self._anda(d)), lambda ok, e: self._na_tela.emit(lambda: self._acabou(ok, e, mover)))

    def _anda(self, d):
        if self._job:
            self._tarefa = d
            self.tarefaMudou.emit()

    def _acabou(self, ok, erro, mover):
        self._job = self._tarefa = None
        self.tarefaMudou.emit()
        fez = "movido" if mover else "copiado"
        self.aviso.emit("Parei no meio; o que faltava ficou onde estava" if erro == "parado" else "Não deu: " + erro if erro else f"1 item {fez}" if ok == 1 else f"{ok} itens {fez}s")
        self.atualiza()
        self._ve_lixo()

    @Slot()
    def para(self):
        if self._job:
            self._job.para_ja = True

    @Slot(str)
    def usaPapel(self, p):
        """A foto vira papel de parede (uma copia dela: apagar a original nao estraga)."""
        def f():
            with open(p, "rb") as a:
                self.cx.papel.recebeu(a.read())
        self._fora(f, lambda r: self.aviso.emit("Não consegui usar essa foto") if isinstance(r, Exception) else None)

    # -- abrir
    @Slot(str)
    def abre(self, p):
        t = disco.tipo(p, os.path.isdir(p))
        if not os.path.exists(p):
            self.aviso.emit("Esse arquivo não está mais lá")
        elif t == "pasta":
            self.vai(p)
        elif t in ("img", "vid", "mus"):
            {"img": self.pedeFoto, "vid": self.pedeVideo, "mus": self.pedeMusica}[t].emit(p)
        else:
            n = abrir.abre(p)
            self.aviso.emit("Abrindo no " + n if n else "Nenhum app daqui abre esse tipo de arquivo")

    def _nome(self):
        l = self._lugar
        if l in disco.raizes():
            return "Memória da caixinha" if l == disco.CASA else os.path.basename(l)
        fixos = {"inicio": "Arquivos", "lixeira": "Lixeira", "armazem": "Armazenamento", "grandes": "Arquivos grandes", "repetidos": "Arquivos repetidos", "fixos": "Favoritos", "rede": "Acesso pela rede"}
        return fixos.get(l) or (espaco.NOMES.get(l[5:], "Arquivos") if l.startswith("tipo:") else "Busca: " + l[6:] if l.startswith("busca:") else os.path.basename(l))

    def _caminho(self):
        r = disco.raiz_de(self._lugar) if self._lugar.startswith("/") else None
        if not r or r == self._lugar:
            return ""
        return " › ".join(["Memória da caixinha" if r == disco.CASA else os.path.basename(r)] + os.path.relpath(self._lugar, r).split("/")[:-1])

    lugar = Property(str, lambda s: s._lugar, notify=mudou)
    nome = Property(str, _nome, notify=mudou)
    caminho = Property(str, _caminho, notify=mudou)
    itens = Property("QVariantList", lambda s: s._itens, notify=mudou)
    lendo = Property(bool, lambda s: s._lendo, notify=mudou)
    ordem = Property(str, lambda s: s._pref["ordem"], notify=mudou)
    grade = Property(bool, lambda s: bool(s._pref["grade"]), notify=mudou)
    fixos = Property("QVariantList", lambda s: s._pref["fixos"], notify=mudou)
    mapa = Property("QVariantMap", lambda s: s._mapa, notify=mudou)
    inicio = Property("QVariantMap", lambda s: s._inicio, notify=inicioMudou)
    lixo = Property(int, lambda s: s._lixo, notify=lixoMudou)
    lixos = Property("QVariantList", lambda s: s._lixos, notify=lixoMudou)
    mao = Property("QVariantMap", lambda s: s._mao or {}, notify=prancha)
    tarefa = Property("QVariantMap", lambda s: s._tarefa or {}, notify=tarefaMudou)
