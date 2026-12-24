"""O que esta tocando: aparelhos MPRIS (YT Music, radio, celular) e MPD (Music Assistant)."""
import os

from gi.repository import Gio, GLib

from .conexoes import conexao


class Mpris:
    def __init__(self, ao_mudar):
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        self.ao_mudar = ao_mudar
        self.escolhido = None
        self.players = {}  # nome dbus -> dict
        self.bus.signal_subscribe("org.freedesktop.DBus", "org.freedesktop.DBus", "NameOwnerChanged",
                                  "/org/freedesktop/DBus", None, Gio.DBusSignalFlags.NONE,
                                  lambda *a: GLib.timeout_add(400, self.atualiza), None)
        self.bus.signal_subscribe(None, "org.freedesktop.DBus.Properties", "PropertiesChanged",
                                  "/org/mpris/MediaPlayer2", None, Gio.DBusSignalFlags.NONE,
                                  lambda *a: GLib.idle_add(self.atualiza), None)
        GLib.timeout_add_seconds(3, lambda: (self.atualiza(), True)[1])
        self.atualiza()

    def _nomes(self):
        try:
            r = self.bus.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus",
                                   "ListNames", None, None, Gio.DBusCallFlags.NONE, 1000, None)
            return [n for n in r.unpack()[0] if n.startswith("org.mpris.MediaPlayer2.")]
        except GLib.Error:
            return []

    def _prop(self, nome, iface, prop):
        try:
            r = self.bus.call_sync(nome, "/org/mpris/MediaPlayer2", "org.freedesktop.DBus.Properties", "Get",
                                   GLib.Variant("(ss)", (iface, prop)), None, Gio.DBusCallFlags.NONE, 800, None)
            return r.unpack()[0]
        except GLib.Error:
            return None

    @staticmethod
    def _nome_amigavel(dbus_nome, ident):
        if "media_player" in dbus_nome.lower() or "media player" in str(ident).lower():
            # celular por Bluetooth (mpris-proxy / AVRCP): "Celular da Ana Media Player" -> "Celular da Ana"
            nome = str(ident).replace("_", " ")
            return nome.replace("Media Player", "").strip() or "Celular"
        n = (dbus_nome + " " + str(ident)).lower()
        for chave, nome in (("shortwave", "Rádio"), ("youtube", "YT Music"), ("chromium", "YT Music"),
                            ("mpd", "Music Assistant")):
            if chave in n:
                return nome
        return ident

    # -- MPD (Music Assistant / HA): nao tem MPRIS, e lido direto pelo socket
    @staticmethod
    def _mpd(*cmds):
        import socket
        try:
            with socket.create_connection((conexao("MPD_HOST", "127.0.0.1"), int(conexao("MPD_PORT", "6600"))), timeout=1) as s:
                f = s.makefile("rw", encoding="utf8", newline="\n")
                f.readline()
                out = {}
                for c in cmds:
                    f.write(c + "\n"); f.flush()
                    while True:
                        l = f.readline()
                        if not l or l.startswith("OK") or l.startswith("ACK"):
                            break
                        k, _, v = l.rstrip("\n").partition(": ")
                        out.setdefault(k, v)
                return out
        except OSError:
            return None

    def _ler_mpd(self):
        d = self._mpd("status", "currentsong")
        if d is None:
            return None
        if "/announcement/" in (d.get("file") or ""):
            # anuncio do Music Assistant (resposta do assistente de voz): toca por cima, nao e reprodutor
            # (senao a regra "um reprodutor por vez" pausava o YT Music a cada resposta)
            return None
        estado = {"play": "Playing", "pause": "Paused"}.get(d.get("state"), "Stopped")
        titulo = d.get("Title") or d.get("Name") or (os.path.basename(d["file"]) if d.get("file") else "")
        if estado == "Stopped" and not titulo:
            return None  # MPD parado e vazio: nao aparece como reprodutor
        return {"nome": "Music Assistant", "estado": estado, "titulo": titulo,
                "artista": d.get("Artist") or d.get("Album") or "", "capa": "",
                "duracao": float(d.get("duration") or d.get("Time") or 0), "trackid": "", "pode_seek": True}

    def atualiza(self):
        novos = {}
        for n in self._nomes():
            md = self._prop(n, "org.mpris.MediaPlayer2.Player", "Metadata") or {}
            ident = self._prop(n, "org.mpris.MediaPlayer2", "Identity") or n.rsplit(".", 1)[-1]
            artista = md.get("xesam:artist") or []
            artista = ", ".join(artista) if isinstance(artista, list) else str(artista)
            titulo = md.get("xesam:title") or ""
            if titulo.strip().lower() == "unknown" and artista:      # radio sem o nome da musica: o Shortwave poe a estacao no artista
                titulo, artista = artista, ""
            novos[n] = {
                "nome": self._nome_amigavel(n, ident),
                "estado": self._prop(n, "org.mpris.MediaPlayer2.Player", "PlaybackStatus") or "Stopped",
                "titulo": titulo,
                "artista": artista,
                "capa": md.get("mpris:artUrl") or "",
                "duracao": (md.get("mpris:length") or 0) / 1e6,  # s (radio ao vivo: 0)
                "trackid": md.get("mpris:trackid") or "",
                "pode_seek": bool(self._prop(n, "org.mpris.MediaPlayer2.Player", "CanSeek")),
            }
        mpd = self._ler_mpd()
        if mpd:
            novos["mpd"] = mpd

        # um reprodutor por vez: quem acabou de comecar a tocar pausa os outros
        comecou = [k for k, v in novos.items()
                   if v["estado"] == "Playing" and self.players.get(k, {}).get("estado") != "Playing"]
        if comecou and self.players:  # na 1a leitura (central recem-aberta) nao pausa ninguem
            novo = comecou[-1]
            self.escolhido = novo
            for k, v in novos.items():
                if k != novo and v["estado"] == "Playing":
                    self._comando(k, "Pause")
                    v["estado"] = "Paused"

        if novos != self.players:
            self.players = novos
            if self.escolhido not in novos:
                tocando = [k for k, v in novos.items() if v["estado"] == "Playing"]
                self.escolhido = tocando[0] if tocando else (next(iter(novos)) if novos else None)
            self.ao_mudar()
        return False

    def atual(self):
        tocando = [k for k, v in self.players.items() if v["estado"] == "Playing"]
        if self.escolhido in self.players and (self.players[self.escolhido]["estado"] == "Playing" or not tocando):
            return self.escolhido
        return tocando[0] if tocando else self.escolhido

    def _comando(self, n, metodo):
        if n == "mpd":
            st = (self.players.get("mpd") or {}).get("estado")
            cmd = {"Pause": "pause 1", "Play": "play", "Next": "next", "Previous": "previous",
                   "PlayPause": "pause 1" if st == "Playing" else "play"}.get(metodo)
            if cmd:
                self._mpd(cmd)
            return
        self.bus.call(n, "/org/mpris/MediaPlayer2", "org.mpris.MediaPlayer2.Player", metodo,
                      None, None, Gio.DBusCallFlags.NONE, 2000, None, None, None)

    def chama(self, metodo):
        n = self.atual()
        if n:
            self._comando(n, metodo)
            GLib.timeout_add(500, self.atualiza)

    # -- tempo de reproducao (barra de progresso do player): a posicao nao tem aviso, e lida a cada segundo
    def posicao(self, cb):
        """cb(posicao_s, duracao_s, pode_buscar) do reprodutor atual (assincrono, nao trava a tela)."""
        n = self.atual()
        p = self.players.get(n or "", {})
        if not n or not p:
            cb(0, 0, False)
            return
        if n == "mpd":
            d = self._mpd("status") or {}
            cb(float(d.get("elapsed") or 0), float(d.get("duration") or p.get("duracao") or 0), True)
            return

        def pronto(bus, res):
            try:
                pos = bus.call_finish(res).unpack()[0] / 1e6
            except GLib.Error:
                pos = 0
            cb(pos, p.get("duracao", 0), p.get("pode_seek", False))
        self.bus.call(n, "/org/mpris/MediaPlayer2", "org.freedesktop.DBus.Properties", "Get",
                      GLib.Variant("(ss)", ("org.mpris.MediaPlayer2.Player", "Position")), None,
                      Gio.DBusCallFlags.NONE, 800, None, pronto)

    def busca_tempo(self, seg):
        """Vai para seg segundos da faixa atual."""
        n = self.atual()
        p = self.players.get(n or "", {})
        if not n or not p:
            return
        if n == "mpd":
            self._mpd(f"seekcur {max(0, seg):.1f}")
            return
        if p.get("trackid"):
            self.bus.call(n, "/org/mpris/MediaPlayer2", "org.mpris.MediaPlayer2.Player", "SetPosition",
                          GLib.Variant("(ox)", (p["trackid"], int(max(0, seg) * 1e6))), None,
                          Gio.DBusCallFlags.NONE, 2000, None, None, None)
            return

        def com_pos(pos, _d, _p):  # sem trackid: Seek e relativo a posicao atual
            self.bus.call(n, "/org/mpris/MediaPlayer2", "org.mpris.MediaPlayer2.Player", "Seek",
                          GLib.Variant("(x)", (int((seg - pos) * 1e6),)), None,
                          Gio.DBusCallFlags.NONE, 2000, None, None, None)
        self.posicao(com_pos)
