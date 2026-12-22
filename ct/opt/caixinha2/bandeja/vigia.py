"""Icones de bandeja dos programas (org.kde.StatusNotifierWatcher). O programa manda o icone e o menu; aqui so se guarda e repassa o toque.
Tudo sem esperar resposta: um programa travado nao pode travar a tela."""
import base64
import re
import struct
import time
import zlib

from gi.repository import Gio, GLib

from partes import apps

NOME, ONDE, ITEM, MENU = "org.kde.StatusNotifierWatcher", "/StatusNotifierWatcher", "org.kde.StatusNotifierItem", "com.canonical.dbusmenu"
XML = """<node><interface name="org.kde.StatusNotifierWatcher">
<method name="RegisterStatusNotifierItem"><arg type="s" direction="in"/></method><method name="RegisterStatusNotifierHost"><arg type="s" direction="in"/></method>
<property name="RegisteredStatusNotifierItems" type="as" access="read"/><property name="IsStatusNotifierHostRegistered" type="b" access="read"/><property name="ProtocolVersion" type="i" access="read"/>
<signal name="StatusNotifierItemRegistered"><arg type="s"/></signal><signal name="StatusNotifierItemUnregistered"><arg type="s"/></signal><signal name="StatusNotifierHostRegistered"/></interface></node>"""


def _png(figuras):
    """A maior figura crua (largura, altura, ARGB) -> endereco que o QML desenha."""
    boas = [f for f in figuras or [] if 0 < f[0] <= 512 and 0 < f[1] <= 512 and len(f[2]) >= f[0] * f[1] * 4]
    if not boas:
        return ""
    w, h, d = max(boas, key=lambda f: f[0])
    d = bytes(d[:w * h * 4])
    c = bytearray(len(d))
    c[0::4], c[1::4], c[2::4], c[3::4] = d[1::4], d[2::4], d[3::4], d[0::4]
    linhas = b"".join(b"\0" + bytes(c[i * w * 4:(i + 1) * w * 4]) for i in range(h))
    p = lambda n, x: struct.pack(">I", len(x)) + n + x + struct.pack(">I", zlib.crc32(n + x))  # noqa: E731
    return "data:image/png;base64," + base64.b64encode(b"\x89PNG\r\n\x1a\n" + p(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
                                                       + p(b"IDAT", zlib.compress(linhas, 1)) + p(b"IEND", b"")).decode()


def linhas(no, nivel=0):
    """Menu do programa -> [{id, texto, liga, marca, risco}]. Submenu vira um titulo com os itens embaixo."""
    out = []
    for n in no[2]:
        i, p, filhos = n
        if p.get("visible") is False:
            continue
        if p.get("type") == "separator":
            if out and not out[-1].get("risco"):
                out.append({"risco": True})
            continue
        t = re.sub(r"_(.)", r"\1", str(p.get("label") or "")).strip()
        if filhos and nivel < 3:
            out += [{"id": -1, "texto": t, "liga": False, "marca": -1}] + linhas(n, nivel + 1)
        elif t:
            out.append({"id": i, "texto": t, "liga": p.get("enabled") is not False, "marca": p.get("toggle-state", 0) if p.get("toggle-type") else -1})
    while out and out[-1].get("risco"):
        out.pop()
    return out


class Vigia:
    def __init__(self, lista_apps, mudou):
        """lista_apps(): apps instalados; mudou(): algum icone chegou, saiu ou trocou."""
        self.apps, self.mudou, self.itens, self._espia = lista_apps, mudou, {}, {}
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        self.bus.register_object(ONDE, Gio.DBusNodeInfo.new_for_xml(XML).interfaces[0], self._chama, self._le_prop, None)
        Gio.bus_own_name_on_connection(self.bus, NOME, Gio.BusNameOwnerFlags.REPLACE, None, None)
        self.bus.signal_subscribe(None, ITEM, None, None, None, Gio.DBusSignalFlags.NONE, self._avisou)
        self._sinal("StatusNotifierHostRegistered", None)

    def _sinal(self, nome, v):
        self.bus.emit_signal(None, ONDE, NOME, nome, v)

    def _le_prop(self, _b, _q, _o, _i, p):
        return GLib.Variant("as", [x["quem"] + x["onde"] for x in self.itens.values()]) if p == "RegisteredStatusNotifierItems" else \
            GLib.Variant("b", True) if p == "IsStatusNotifierHostRegistered" else GLib.Variant("i", 0)

    def _chama(self, _b, quem, _o, _i, metodo, par, inv):
        inv.return_value(None)
        if metodo != "RegisterStatusNotifierItem":
            return
        s = par.unpack()[0]
        nome, onde = (quem, s) if s.startswith("/") else (s, "/StatusNotifierItem")
        ch = quem + onde
        if ch in self.itens:
            return self._le(ch)
        self.itens[ch] = {"chave": ch, "quem": nome, "dono": quem, "onde": onde, "pronto": False}
        # o programa fechou ou caiu: o icone sai junto
        self._espia[ch] = Gio.bus_watch_name_on_connection(self.bus, quem, Gio.BusNameWatcherFlags.NONE, None, lambda *_a, c=ch: self._saiu(c))
        self._sinal("StatusNotifierItemRegistered", GLib.Variant("(s)", (nome + onde,)))
        self._le(ch)

    def _saiu(self, ch):
        x = self.itens.pop(ch, None)
        e = self._espia.pop(ch, None)
        if e:
            GLib.idle_add(lambda: Gio.bus_unwatch_name(e) and False)
        if x:
            self._sinal("StatusNotifierItemUnregistered", GLib.Variant("(s)", (x["quem"] + x["onde"],)))
            self.mudou()

    def _avisou(self, _b, quem, onde, _i, _s, _p):
        if quem + onde in self.itens:
            self._le(quem + onde)

    def _pede(self, x, onde, iface, metodo, par, volta=None):
        def f(b, r):
            try:
                v = b.call_finish(r).unpack()
            except GLib.Error as e:
                print("bandeja:", metodo, e.message[:120], flush=True)
                v = None
            if volta:
                volta(v)
        self.bus.call(x["quem"], onde, iface, metodo, par, None, Gio.DBusCallFlags.NONE, 4000, None, f)

    def _le(self, ch):
        x = self.itens[ch]

        def f(v):
            if not v or ch not in self.itens:
                return
            p = v[0]
            at = p.get("Status") == "NeedsAttention"
            nome, tema = (at and p.get("AttentionIconName")) or p.get("IconName") or "", p.get("IconThemePath") or ""
            fig = _png((at and p.get("AttentionIconPixmap")) or p.get("IconPixmap"))
            if not fig and nome:
                arq = next((q for e in ("", ".svg", ".png") if (q := (nome if nome.startswith("/") else f"{tema}/{nome}") + e).startswith("/") and apps.os.path.isfile(q)), "") \
                    or apps.icone(Gio.ThemedIcon.new(nome))
                fig = "file://" + arq if arq else ""
            i, t = str(p.get("Id") or ""), str(p.get("Title") or "")
            x.update(id=i, titulo=t or i or "App", estado=p.get("Status") or "Active", so_menu=bool(p.get("ItemIsMenu")) or x.get("so_menu", False), menu=p.get("Menu") or "", img=fig, pronto=True, app=self._app(i, t, nome, x["quem"]))
            self.mudou()
        self._pede(x, x["onde"], "org.freedesktop.DBus.Properties", "GetAll", GLib.Variant("(s)", (ITEM,)), f)

    def _app(self, *nomes):
        """O app instalado dono do icone, ou "". Compara pelo id e pelo nome, sem pontos nem maiusculas."""
        l = lambda s: re.sub(r"[^a-z0-9]", "", s.lower().removesuffix("-symbolic"))  # noqa: E731
        ns = [l(n) for n in nomes if len(l(n)) > 3]
        todos = self.apps()
        for a in todos:
            if l(a["id"]) in ns or l(a["nome"]) in ns:
                return a["id"]
        for a in todos:
            curto = l(a["nome"])
            if len(curto) > 4 and any(n.startswith(curto) or l(a["id"]) in n for n in ns):
                return a["id"]
        return ""

    # -- toque e menu
    def toca(self, ch, recusou, x=600, y=1200):
        """recusou(): programa que so tem menu (os de GTK nem respondem ao toque)."""
        i = self.itens.get(ch)

        def f(v):
            if v is None and ch in self.itens:
                self.itens[ch]["so_menu"] = True
                self.mudou()
                recusou()
        if i:
            self._pede(i, i["onde"], ITEM, "Activate", GLib.Variant("(ii)", (x, y)), f)

    def menu(self, ch, volta):
        i = self.itens.get(ch)
        if not i or not i.get("menu") or i["menu"] == "/NO_DBUSMENU":
            return volta([])
        self._pede(i, i["menu"], MENU, "AboutToShow", GLib.Variant("(i)", (0,)), lambda _v: self._pede(
            i, i["menu"], MENU, "GetLayout", GLib.Variant("(iias)", (0, -1, [])), lambda v: volta(linhas(v[1]) if v else [])))

    def clica(self, ch, item):
        i = self.itens.get(ch)
        if i:
            self._pede(i, i["menu"], MENU, "Event", GLib.Variant("(isvu)", (item, "clicked", GLib.Variant("i", 0), int(time.time()) & 0xFFFFFFFF)))

    def pid(self, ch, volta):
        i = self.itens.get(ch)
        if i:
            self.bus.call("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", "GetConnectionUnixProcessID", GLib.Variant("(s)", (i["dono"],)), None,
                          Gio.DBusCallFlags.NONE, 3000, None, lambda b, r: volta(b.call_finish(r).unpack()[0]))
