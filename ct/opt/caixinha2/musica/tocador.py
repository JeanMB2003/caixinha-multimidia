"""Processo do player de musica (GStreamer). Fala com a tela por linhas de JSON e com o resto pelo MPRIS:
por isso aparece sozinho no player da tela inicial, da central, do Home Assistant e do app do Windows."""
import json
import os
import random
import sys
import threading

import gi
gi.require_version("Gst", "1.0")
from gi.repository import Gio, GLib, Gst  # noqa: E402

NOME, CAMINHO, TOCA = "org.mpris.MediaPlayer2.caixinhamusica", "/org/mpris/MediaPlayer2", "org.mpris.MediaPlayer2.Player"
XML = """<node><interface name="org.mpris.MediaPlayer2"><method name="Raise"/><method name="Quit"/>
<property name="CanQuit" type="b" access="read"/><property name="CanRaise" type="b" access="read"/><property name="HasTrackList" type="b" access="read"/>
<property name="Identity" type="s" access="read"/><property name="SupportedUriSchemes" type="as" access="read"/><property name="SupportedMimeTypes" type="as" access="read"/></interface>
<interface name="org.mpris.MediaPlayer2.Player"><method name="Next"/><method name="Previous"/><method name="Pause"/><method name="PlayPause"/><method name="Stop"/><method name="Play"/>
<method name="Seek"><arg type="x" direction="in"/></method><method name="SetPosition"><arg type="o" direction="in"/><arg type="x" direction="in"/></method><method name="OpenUri"><arg type="s" direction="in"/></method>
<signal name="Seeked"><arg type="x"/></signal>
<property name="PlaybackStatus" type="s" access="read"/><property name="LoopStatus" type="s" access="read"/><property name="Shuffle" type="b" access="read"/><property name="Metadata" type="a{sv}" access="read"/>
<property name="Volume" type="d" access="read"/><property name="Position" type="x" access="read"/><property name="Rate" type="d" access="read"/><property name="MinimumRate" type="d" access="read"/><property name="MaximumRate" type="d" access="read"/>
<property name="CanGoNext" type="b" access="read"/><property name="CanGoPrevious" type="b" access="read"/><property name="CanPlay" type="b" access="read"/><property name="CanPause" type="b" access="read"/>
<property name="CanSeek" type="b" access="read"/><property name="CanControl" type="b" access="read"/></interface></node>"""
V = GLib.Variant


class Tocador:
    def __init__(self):
        Gst.init(None)
        self.pb = Gst.ElementFactory.make("playbin3")
        self.pb.set_property("video-sink", Gst.ElementFactory.make("fakesink"))
        b = self.pb.get_bus()
        b.add_signal_watch()
        b.connect("message", self._recado)
        self.fila, self.ordem, self.i, self.toca, self.ale, self.rep, self.dono, self.ruins, self.fim = [], [], -1, False, False, 0, 0, 0, 0
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        for i in Gio.DBusNodeInfo.new_for_xml(XML).interfaces:
            self.bus.register_object(CAMINHO, i, self._chamou, self._le, None)
        GLib.timeout_add(500, self._relogio)

    # -- fila
    def agora(self):
        return self.fila[self.ordem[self.i]] if 0 <= self.i < len(self.ordem) else None

    def embaralha(self, primeiro):
        self.ordem = list(range(len(self.fila)))
        if self.ale:
            random.shuffle(self.ordem)
            if primeiro in self.ordem:
                self.ordem.remove(primeiro)
                self.ordem.insert(0, primeiro)
        self.i = self.ordem.index(primeiro) if primeiro in self.ordem else 0

    def carrega(self, tocar=True):
        f = self.agora()
        self.pb.set_state(Gst.State.NULL)
        if not f:
            self.toca = False
            return self.conta()
        self.pb.set_property("uri", Gst.filename_to_uri(f["p"]))
        self.toca = tocar
        self.pb.set_state(Gst.State.PLAYING if tocar else Gst.State.PAUSED)
        if not self.dono:
            self.dono = Gio.bus_own_name_on_connection(self.bus, NOME, Gio.BusNameOwnerFlags.REPLACE, None, None)
        self.conta()

    def anda(self, n, sozinha=False):
        if not self.fila:
            return
        if sozinha and self.rep == 2:
            return self.carrega()
        k = self.i + n
        if n < 0 and self.pos() > 4:      # voltar no meio da musica: recomeca ela
            return self.vai(0)
        if k >= len(self.ordem):
            if sozinha and self.rep == 0:
                self.i = 0
                return self.carrega(False)
            k = 0
        self.i = max(0, k)
        self.carrega()

    def estado(self, tocar):
        if not self.agora():
            return
        self.toca = tocar
        self.pb.set_state(Gst.State.PLAYING if tocar else Gst.State.PAUSED)
        self.conta()

    def vai(self, s):
        self.pb.seek_simple(Gst.Format.TIME, Gst.SeekFlags.FLUSH | Gst.SeekFlags.ACCURATE, int(max(0, s) * Gst.SECOND))
        self.bus.emit_signal(None, CAMINHO, TOCA, "Seeked", V("(x)", (int(s * 1e6),)))
        self.conta()

    def para(self):
        self.pb.set_state(Gst.State.NULL)
        self.fila, self.ordem, self.i, self.toca = [], [], -1, False
        if self.dono:
            Gio.bus_unown_name(self.dono)
            self.dono = 0
        self.conta()

    def pos(self):
        r = self.pb.query_position(Gst.Format.TIME)
        return r[1] / Gst.SECOND if r[0] else 0

    def dur(self):
        r = self.pb.query_duration(Gst.Format.TIME)
        return r[1] / Gst.SECOND if r[0] and r[1] > 0 else (self.agora() or {}).get("d", 0)

    def _recado(self, _b, m):
        if m.type == Gst.MessageType.EOS:
            self.ruins = 0
            self.anda(1, True)
        elif m.type == Gst.MessageType.ERROR:
            self.ruins += 1
            self.diz(erro=os.path.basename((self.agora() or {}).get("p", "")))
            if self.ruins < min(5, len(self.fila)):      # estragada: pula, sem ficar rodando para sempre
                self.anda(1)
            else:
                self.estado(False)
        elif m.type == Gst.MessageType.DURATION_CHANGED or (m.type == Gst.MessageType.STATE_CHANGED and m.src == self.pb and m.parse_state_changed()[1] == Gst.State.PLAYING):
            self.ruins = 0 if self.pos() > 1 else self.ruins
            self.conta()

    # -- para a tela
    def diz(self, **k):
        try:
            print(json.dumps(k), flush=True)
        except OSError:
            os._exit(0)

    def conta(self):
        f = self.agora()
        self.diz(agora=f["p"] if f else "", toca=self.toca, pos=round(self.pos(), 1), dur=round(self.dur(), 1), ale=self.ale, rep=self.rep, i=self.i, n=len(self.fila), falta=max(0, round((self.fim - GLib.get_monotonic_time()) / 1e6)) if self.fim else 0)
        self.bus.emit_signal(None, CAMINHO, "org.freedesktop.DBus.Properties", "PropertiesChanged",
                             V("(sa{sv}as)", (TOCA, {k: self._le(None, None, None, None, k) for k in ("PlaybackStatus", "Metadata", "LoopStatus", "Shuffle")}, [])))
        return False

    def _relogio(self):
        if self.fim and GLib.get_monotonic_time() > self.fim:
            self.fim = 0
            self.estado(False)
        if self.toca:
            self.diz(pos=round(self.pos(), 1), dur=round(self.dur(), 1), falta=max(0, round((self.fim - GLib.get_monotonic_time()) / 1e6)) if self.fim else 0)
        return True

    # -- MPRIS
    def _le(self, _c, _s, _o, _i, p):
        f = self.agora() or {}
        if p == "Metadata":
            d = {"mpris:trackid": V("o", f"/br/casa/musica/{self.i if self.i >= 0 else 'nada'}")}
            if f:
                d.update({"xesam:title": V("s", f.get("t") or ""), "xesam:artist": V("as", [f["a"]] if f.get("a") else []), "xesam:album": V("s", f.get("al") or ""),
                          "xesam:url": V("s", GLib.filename_to_uri(f["p"])), "mpris:length": V("x", int(self.dur() * 1e6))})
                if f.get("capa"):
                    d["mpris:artUrl"] = V("s", f["capa"])
            return V("a{sv}", d)
        return {"Identity": V("s", "Música"), "SupportedUriSchemes": V("as", ["file"]), "SupportedMimeTypes": V("as", ["audio/mpeg"]),
                "PlaybackStatus": V("s", "Playing" if self.toca else "Paused" if f else "Stopped"), "LoopStatus": V("s", ("None", "Playlist", "Track")[self.rep]), "Shuffle": V("b", self.ale),
                "Position": V("x", int(self.pos() * 1e6)), "Volume": V("d", 1.0), "Rate": V("d", 1.0), "MinimumRate": V("d", 1.0), "MaximumRate": V("d", 1.0)}.get(p) or V("b", p.startswith("Can") and p not in ("CanQuit", "CanRaise") and bool(f))

    def _chamou(self, _c, _s, _o, _i, m, a, inv):
        a = a.unpack()
        if m in ("Next", "Previous"):
            self.anda(1 if m == "Next" else -1)
        elif m == "PlayPause":
            self.estado(not self.toca)
        elif m in ("Play", "Pause"):
            self.estado(m == "Play")
        elif m == "Stop":
            self.para()
        elif m == "Seek":
            self.vai(self.pos() + a[0] / 1e6)
        elif m == "SetPosition":
            self.vai(a[1] / 1e6)
        inv.return_value(None)

    # -- pedidos da tela
    def pedido(self, d):
        if "fila" in d:
            self.fila = d["fila"]
            self.embaralha(d.get("i", 0))
            self.carrega()
        if "ale" in d:
            k = self.ordem[self.i] if 0 <= self.i < len(self.ordem) else 0
            self.ale = d["ale"]
            self.embaralha(k)
            self.conta()
        if "rep" in d:
            self.rep = d["rep"]
            self.conta()
        if "vai" in d:
            self.vai(d["vai"])
        if "dorme" in d:
            self.fim = GLib.get_monotonic_time() + d["dorme"] * 60e6 if d["dorme"] else 0
            self.conta()
        if "faz" in d:
            {"alterna": lambda: self.estado(not self.toca), "prox": lambda: self.anda(1), "ant": lambda: self.anda(-1), "para": self.para, "pausa": lambda: self.estado(False), "toca": lambda: self.estado(True)}[d["faz"]]()
        return False


def main():
    t = Tocador()

    def le():
        for l in sys.stdin:
            GLib.idle_add(t.pedido, json.loads(l))
        os._exit(0)      # a tela fechou
    threading.Thread(target=le, daemon=True).start()
    GLib.MainLoop().run()


if __name__ == "__main__":
    main()
