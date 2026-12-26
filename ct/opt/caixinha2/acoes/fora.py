"""Porta de entrada pelo D-Bus: br.casa.multimidia, o mesmo endereco da interface antiga.
caixinha_bt.py (Home Assistant, Quíron, telinha) e o app do Windows ja falam com ele: abrir, link, tela, tema, pc, aviso - e "faz", com a lista toda."""
import json
import os

from gi.repository import Gio, GLib

NOME, CAMINHO = "br.casa.multimidia", "/br/casa/multimidia"


class Porta:
    def __init__(self, cx, acoes, prefs, estilo):
        self.cx, self.acoes, self.prefs, self.estilo = cx, acoes, prefs, estilo
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        g = Gio.SimpleActionGroup()
        for nome, f in {"abrir": lambda v: acoes.faz("abrir", v), "link": self._link, "tema": self._tema, "pc": self._pc,
                        "aviso": lambda v: acoes.faz("aviso", v), "faz": self._faz, "tela": lambda v: print("tela:", v, "(ainda sem girar)", flush=True)}.items():
            a = Gio.SimpleAction.new(nome, GLib.VariantType.new("s"))
            a.connect("activate", lambda _a, v, f=f: f(v.get_string()))
            g.add_action(a)
        self.grupo = g
        self.id = self.bus.export_action_group(CAMINHO, g)
        Gio.bus_own_name_on_connection(self.bus, NOME, Gio.BusNameOwnerFlags.REPLACE, None, None)

    def _faz(self, v):
        n, _, a = v.partition(" ")
        r = self.acoes.faz(n, a)
        if r != "ok":
            print("faz:", v, r, flush=True)

    def _link(self, u):
        if u.lower().startswith(("http://", "https://")):
            self.cx.abre_link(u)

    def _tema(self, v):
        k, _, val = v.partition("=")
        self.estilo.pede(k, val)

    def _pc(self, v):
        """Pedidos do app do Windows (pc_mais.py ja conferiu os valores)."""
        k, _, val = v.partition("=")
        if k == "brilho":
            self.acoes.faz("brilho", val)
        elif k == "volume":  # o som ja mudou (caixinha_bt.py): aqui so mostra
            self.cx._poe_vol(max(0, min(100, int(val))))
            self.acoes.barra.emit("volume")
        elif k == "ajuste":
            self.prefs.poe(**json.loads(val))
        elif k == "pref":
            self.prefs.muda(*json.loads(val))
        elif k == "descanso":
            self.acoes.faz("descanso", "" if val == "1" else "sair")
        elif k == "camera":
            self.acoes.faz("camera", val)
        elif k == "texto":
            self.cx.aviso.emit("Texto do PC copiado")
        elif k == "links":
            self.cx.mudou.emit()
        elif k == "reiniciar":
            self.cx.aviso.emit("Reiniciando a interface…")
            GLib.timeout_add(700, lambda: os._exit(0))
