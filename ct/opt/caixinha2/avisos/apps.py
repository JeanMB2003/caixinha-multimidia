"""Avisos dos programas (org.freedesktop.Notifications): ZapZap, Telegram, Loja... Com botoes, foto e resposta.
Em ajustes.json, notif_apps diz o que cada app pode: "tudo", "central" (so guarda, nao aparece) ou "nada"."""
import html
import re
import struct
import zlib
import base64

from gi.repository import Gio, GLib

XML = """<node><interface name="org.freedesktop.Notifications">
<method name="GetCapabilities"><arg type="as" direction="out"/></method>
<method name="Notify"><arg type="s" direction="in"/><arg type="u" direction="in"/><arg type="s" direction="in"/><arg type="s" direction="in"/><arg type="s" direction="in"/>
<arg type="as" direction="in"/><arg type="a{sv}" direction="in"/><arg type="i" direction="in"/><arg type="u" direction="out"/></method>
<method name="CloseNotification"><arg type="u" direction="in"/></method>
<method name="GetServerInformation"><arg type="s" direction="out"/><arg type="s" direction="out"/><arg type="s" direction="out"/><arg type="s" direction="out"/></method>
<signal name="NotificationClosed"><arg type="u"/><arg type="u"/></signal><signal name="ActionInvoked"><arg type="u"/><arg type="s"/></signal>
<signal name="NotificationReplied"><arg type="u"/><arg type="s"/></signal></interface></node>"""
ONDE, NOME = "/org/freedesktop/Notifications", "org.freedesktop.Notifications"


def _limpo(t):
    return html.unescape(re.sub(r"<[^>]*>", "", re.sub(r"<br\s*/?>", "\n", t))).strip()


def _png(v):
    """Foto crua que veio no aviso (iiibiiay) -> endereco que o QML desenha."""
    w, h, passo, alfa, bits, canais, dados = v.unpack()
    if bits != 8 or not 0 < w <= 512 or not 0 < h <= 512:
        return ""
    b = bytes(dados)
    linhas = b"".join(b"\0" + b[i * passo:i * passo + w * canais] for i in range(h))
    p = lambda n, d: struct.pack(">I", len(d)) + n + d + struct.pack(">I", zlib.crc32(n + d))  # noqa: E731
    return "data:image/png;base64," + base64.b64encode(b"\x89PNG\r\n\x1a\n" + p(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6 if alfa else 2, 0, 0, 0))
                                                       + p(b"IDAT", zlib.compress(linhas, 1)) + p(b"IEND", b"")).decode()


class Apps:
    def __init__(self, cx, avisos, prefs):
        self.cx, self.av, self.prefs, self.n = cx, avisos, prefs, 0
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        self.bus.register_object(ONDE, Gio.DBusNodeInfo.new_for_xml(XML).interfaces[0], self._chama, None, None)
        Gio.bus_own_name_on_connection(self.bus, NOME, Gio.BusNameOwnerFlags.REPLACE, None, None)

    def _sinal(self, nome, tipo, *v):
        self.bus.emit_signal(None, ONDE, NOME, nome, GLib.Variant(tipo, v))

    def _chama(self, _b, _quem, _o, _i, metodo, par, inv):
        if metodo == "GetCapabilities":
            r = GLib.Variant("(as)", (["body", "actions", "icon-static", "persistence", "inline-reply"],))
        elif metodo == "GetServerInformation":
            r = GLib.Variant("(ssss)", ("Caixinha", "Caixinha", "2.0", "1.2"))
        elif metodo == "CloseNotification":
            n = par.unpack()[0]
            self.av.saiu(f"app:{n}")
            self._sinal("NotificationClosed", "(uu)", n, 3)
            r = None
        else:
            try:
                r = GLib.Variant("(u)", (self._novo(par),))
            except Exception as e:
                print("aviso de app:", type(e).__name__, e, flush=True)
                r = GLib.Variant("(u)", (0,))
        inv.return_value(r)

    def _de_quem(self, nome, dica):
        """O app da gaveta que mandou, para usar o icone dele."""
        for x in (dica, nome):
            i = self.cx.appDaJanela(x) if x else ""
            a = next((a for a in self.cx._apps if x and (a["id"].lower() in (i.lower(), x.lower()) or a["nome"].lower() == x.lower())), None)
            if a:
                return a
        return None

    def _novo(self, par):
        nome, troca, icone, titulo, corpo, acoes, _d, prazo = par.unpack()
        dicas = par.get_child_value(6)
        dica = lambda k: dicas.lookup_value(k, None)  # noqa: E731
        d = dica("desktop-entry")
        a = self._de_quem(nome, d.get_string() if d else "")
        quem = a["nome"] if a else nome or "App"
        pode = self.prefs.p["notif_apps"].get(quem)
        if pode is None:         # app novo: entra na lista dos Ajustes, liberado
            pode = "tudo"
            self.prefs.poe(notif_apps={**self.prefs.p["notif_apps"], quem: pode})
        if not troca:
            self.n = troca = self.n + 1
        if pode == "nada":
            return troca
        img = ""
        for k in ("image-data", "image_data", "icon_data"):
            if (v := dica(k)) is not None:
                img = _png(v)
                break
        arq = dica("image-path")
        arq = (arq.get_string() if arq else "") or icone
        if not img and arq.startswith(("/", "file://")):
            img = arq if arq.startswith("file") else "file://" + arq
        pares = [[acoes[i], acoes[i + 1]] for i in range(0, len(acoes) - 1, 2)]
        resp = any(k == "inline-reply" for k, _ in pares)
        urg = dica("urgency")

        def faz(qual, texto, n=troca):
            if qual == "inline-reply":
                self._sinal("NotificationReplied", "(us)", n, texto)
            elif qual:
                self._sinal("ActionInvoked", "(us)", n, qual)
            self._sinal("NotificationClosed", "(uu)", n, 2)
        fica = urg is not None and urg.get_byte() == 2
        self.av.poe({"id": f"app:{troca}", "grupo": "app:" + quem, "nome": quem, "app": a["id"] if a else "", "titulo": _limpo(titulo)[:120] or quem, "texto": _limpo(corpo)[:400], "img": img,
                     "acoes": [p for p in pares if p[0] not in ("default", "inline-reply", "settings")][:3], "abre": any(k == "default" for k, _ in pares), "resp": resp, "faz": faz,
                     "segundos": 0 if fica or prazo == 0 else max(5, min(30, prazo // 1000)) if prazo > 0 else 8}, pode == "tudo")
        return troca
