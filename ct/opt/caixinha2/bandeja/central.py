"""O objeto "bj" da tela: o que aparece na bandeja e como cada app abre. Guarda em bandeja.json."""
import json
import os

from PySide6.QtCore import Property, QObject, Signal, Slot

from acoes.lista import limpa
from bandeja.vigia import Vigia
from partes.arquivos import grava, le
from partes.encerra import encerra

ARQ = os.environ.get("CX_BANDEJA", "bandeja.json")
FABRICA = ["links", "casa", "cameras", "relogio", "monitor"]
JANELA = {"links", "casa", "cameras", "relogio", "arquivos", "lixeira", "musicas", "video", "fotos", "monitor", "ajustes", "radio", "org.telegram.desktop"}      # de fabrica, estes abrem no flutuante


class Bandeja(QObject):
    mudou = Signal()
    soMenu = Signal(str)                 # o programa nao abre pelo toque: mostra o menu dele
    menuPronto = Signal(str, str)        # chave, linhas em texto

    def __init__(self, cx):
        super().__init__(cx)
        self.cx = cx
        g = le(ARQ, {})
        self._fixos, self._modos, self._dentro = g.get("apps", FABRICA), g.get("modos", {}), bool(g.get("teclado_dentro", True))
        self.vigia = Vigia(lambda: cx._apps, self.mudou.emit)
        cx.avisos.mudou.connect(self.mudou)
        cx.acoes.junta({"bandeja": self._acao})

    def _grava(self):
        grava(ARQ, {"apps": self._fixos, "modos": self._modos, "teclado_dentro": self._dentro})
        self.mudou.emit()

    def _acao(self, v):
        """sem valor: abre ou fecha a bandeja. Com o nome de um app: abre ele do jeito dele."""
        n = limpa(v)
        if n in ("", "abrir", "fechar", "sair"):
            self.cx.acoes.tela.emit("bandeja", n)
            return ""
        for x in self._itens():
            if n in limpa(x["nome"]):
                self.cx.acoes.tela.emit("bandeja_app", x["chave"])
                return ""
        return f"nao achei {v} na bandeja"

    def _itens(self):
        n = {}
        for a in self.cx.avisos._l:
            if a["app"]:
                n[a["app"]] = n.get(a["app"], 0) + 1
        nomes = {a["id"]: a["nome"] for a in self.cx._apps}
        out = [{"chave": i["chave"], "app": i["app"], "nome": nomes.get(i["app"]) or i["titulo"], "img": i["img"], "linux": True, "menu": i["so_menu"],
                "novos": n.get(i["app"], 0), "chama": i["estado"] == "NeedsAttention"}
               for i in self.vigia.itens.values() if i["pronto"]]
        ja = {x["app"] for x in out}
        return out + [{"chave": a, "app": a, "nome": nomes[a], "img": "", "linux": False, "menu": False, "novos": n.get(a, 0), "chama": False} for a in self._fixos if a in nomes and a not in ja]

    @Slot(str, result=str)
    def modo(self, app):
        return self._modos.get(app) or ("janela" if app in JANELA else "cheia")

    @Slot(str)
    def trocaModo(self, app):
        self._modos = {**self._modos, app: "cheia" if self.modo(app) == "janela" else "janela"}
        self._grava()

    @Slot(str, bool)
    def poe(self, app, sim):
        self._fixos = [x for x in self._fixos if x != app] + ([app] if sim else [])
        self._grava()

    @Slot(bool)
    def poeTeclado(self, dentro):
        self._dentro = dentro
        self._grava()

    @Slot(str)
    def toca(self, chave):
        self.vigia.toca(chave, lambda: self.soMenu.emit(chave))

    @Slot(str)
    def pedeMenu(self, chave):
        self.vigia.menu(chave, lambda l: self.menuPronto.emit(chave, json.dumps(l)))

    @Slot(str, int)
    def clica(self, chave, item):
        self.vigia.clica(chave, item)

    @Slot(str)
    def encerra(self, chave):
        app = self.vigia.itens.get(chave, {}).get("app", "")
        self.vigia.pid(chave, lambda p: encerra(p, app))

    @Slot(str, result=bool)
    def temIcone(self, app):
        """O programa tem icone aqui: fechar a janela nao precisa encerrar ele."""
        return any(i["pronto"] and i["app"] == app for i in self.vigia.itens.values())

    # em texto: a tela so refaz os icones quando algo mudou mesmo
    itens = Property(str, lambda s: json.dumps(s._itens()), notify=mudou)
    fixos = Property("QStringList", lambda s: s._fixos, notify=mudou)
    modos = Property("QVariantMap", lambda s: s._modos, notify=mudou)
    dentro = Property(bool, lambda s: s._dentro, notify=mudou)
