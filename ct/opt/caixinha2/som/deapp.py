"""O som de cada app: a musica que ele toca e o mudo so dele (miniatura da barra)."""
import json
import os
import subprocess
import threading

from gi.repository import GLib
from PySide6.QtCore import Property, QObject, Qt, QTimer, Signal, Slot

# quando o programa nao diz o numero dele (Flatpak), vale o nome
NOMES = {"radio": ("shortwave",), "ytmusic": ("youtube",), "musicas": ("caixinhamusica",), "org.telegram.desktop": ("telegram",)}


def _pai(pid):
    try:
        with open(f"/proc/{pid}/stat") as f:
            return int(f.read().rsplit(")", 1)[1].split()[1])
    except (OSError, ValueError, IndexError):
        return 0


def e_de(pid, dono):
    """pid e o programa "dono" ou um filho dele?"""
    n = 0
    while pid > 1 and n < 12:
        if pid == dono:
            return True
        pid, n = _pai(pid), n + 1
    return False


def saidas():
    try:
        r = subprocess.run(["pactl", "-f", "json", "list", "sink-inputs"], capture_output=True, text=True, timeout=3)
        return json.loads(r.stdout or "[]")
    except (OSError, ValueError, subprocess.SubprocessError):
        return []


class SomDoApp(QObject):
    mudou = Signal()
    _na_tela = Signal(object)

    def __init__(self, cx):
        super().__init__(cx)
        self.cx = cx
        self._e, self._pids, self._mudos, self._lendo = {}, {}, {}, False
        self._na_tela.connect(self._chega, Qt.QueuedConnection)
        self.t = QTimer(self, interval=1500)      # app mudo que abre outro som continua mudo
        self.t.timeout.connect(self._vigia)

    def _vigia(self):
        mortos = [i for i, p in self._mudos.items() if p and not os.path.exists(f"/proc/{p}")]
        for i in mortos:      # o app fechou: abre com som da proxima vez
            del self._mudos[i]
            self._e.pop(i, None)
        if mortos:
            self.mudou.emit()
        if not self._mudos:
            return self.t.stop()
        self._le(list(self._mudos.items()), True)

    def _player(self, ident, pid):
        """(nome no barramento, dados) de quem toca dentro deste app; o que esta tocando vem primeiro."""
        out = []
        for n, p in list(self.cx.mpris.players.items()):
            if n == "mpd":
                continue
            if n not in self._pids:
                try:
                    self._pids[n] = self.cx.mpris.bus.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", "GetConnectionUnixProcessID",
                                                               GLib.Variant("(s)", (n,)), None, 0, 800, None).unpack()[0]
                except GLib.Error:
                    self._pids[n] = 0
            interno = pid == os.getpid()
            if (not interno and pid and e_de(self._pids[n], pid)) or any(x in n.lower() for x in NOMES.get(ident, ())):
                out.append((p["estado"] != "Playing", not p["titulo"], n, p))
        return min(out, key=lambda x: x[:3])[2:] if out else ("", {})

    @staticmethod
    def _meus(ident, pid, l):
        def meu(s):
            q = s.get("properties") or {}
            try:
                n = int(q.get("application.process.id") or 0)
            except ValueError:
                n = 0
            nome = f"{q.get('application.name', '')} {q.get('application.id', '')} {q.get('node.name', '')}".lower()
            return (pid and pid != os.getpid() and n and e_de(n, pid)) or any(x in nome for x in NOMES.get(ident, ()))
        return [s for s in l if meu(s)]

    def _le(self, quem, so_mudos=False):
        if self._lendo:
            return
        self._lendo = True

        def f():
            novo = {}
            try:
                l = saidas()
                for ident, pid in quem:
                    n, p = self._player(ident, pid)
                    meus = self._meus(ident, self._pids.get(n) if pid == os.getpid() else pid, l)      # a musica da caixinha toca num programa a parte
                    mudo = ident in self._mudos
                    for s in meus:       # quem manda e o botao: o servidor de som guarda o mudo pelo nome e confunde dois Chromium
                        if bool(s.get("mute")) != mudo:
                            subprocess.run(["pactl", "set-sink-input-mute", str(s["index"]), "1" if mudo else "0"], timeout=3)
                    novo[ident] = {"som": bool(meus) or bool(n) or mudo, "mudo": mudo, "musica": bool(p.get("titulo")), "player": n, "titulo": p.get("titulo", ""),
                                   "artista": p.get("artista", ""), "capa": p.get("capa", ""), "tocando": p.get("estado") == "Playing"}
            except Exception as e:
                print("som do app:", type(e).__name__, flush=True)
            self._na_tela.emit((novo, so_mudos))
        threading.Thread(target=f, daemon=True).start()

    def _chega(self, r):
        self._lendo = False
        n = {**self._e, **r[0]} if r[1] else r[0]
        if n != self._e:
            self._e = n
            self.mudou.emit()

    @Slot(str)
    def olha(self, quem):
        """[[ident, pid], ...] das miniaturas abertas."""
        self._le([(i, p or os.getpid()) for i, p in json.loads(quem)])

    @Slot(str, str)
    def faz(self, ident, metodo):
        n = (self._e.get(ident) or {}).get("player")
        if n and metodo in ("PlayPause", "Next", "Previous"):
            self.cx.mpris._comando(n, metodo)
            GLib.timeout_add(400, self.cx.mpris.atualiza)

    @Slot(str)
    def solta(self, ident):
        """Clicou no selo de mudo da barra: volta o som."""
        if ident in self._mudos:
            self.mudo(ident, self._mudos[ident])

    @Slot(str, int)
    def mudo(self, ident, pid):
        pid = pid or os.getpid()
        if ident in self._mudos:
            del self._mudos[ident]
        else:
            self._mudos[ident] = pid
        sim = ident in self._mudos
        self._e = {**self._e, ident: {**self._e.get(ident, {}), "som": True, "mudo": sim}}
        self.mudou.emit()
        self.t.start() if self._mudos else self.t.stop()
        QTimer.singleShot(0, lambda: self._le([(ident, pid)], True))

    mudos = Property("QVariantList", lambda s: list(s._mudos), notify=mudou)      # a barra marca estes
    e = Property("QVariantMap", lambda s: s._e, notify=mudou)
