"""Mudo e ajustes do microfone direto no programa de voz, sem o Home Assistant. Mesma forma de casa_ha.HA: estados, servico, otimista.
O mudo vai pela porta local do proprio programa (6055) e nao depende do Quiron. O resto vai pelo servico quiron-voz (ajustes_voz.py),
que ja tem a unica ligacao que o programa aceita sem tirar a voz de ninguem."""
import base64
import json
import os
import socket
import struct
import threading
import time

AVISOS = os.environ.get("VOZ_URL", "ws://127.0.0.1:6055/")
SOQUETE = os.environ.get("QUIRON_VOZ_AJUSTES", "/run/quiron-voz/ajustes.sock")
MUDO = "switch.caixinha_voz_mute"
DEMAIS = {"agc": "number.caixinha_voz_mic_auto_gain", "ruido": "select.caixinha_voz_mic_noise_suppression", "volume": "number.caixinha_voz_mic_volume",
          "palavra1": "select.caixinha_voz_wake_word", "palavra2": "select.caixinha_voz_wake_word_2", "sens1": "number.caixinha_voz_wake_word_1_sensitivity",
          "pensa": "switch.caixinha_voz_thinking_sound"}
DE = {e: k for k, e in DEMAIS.items()}
CONFIRMA = 2.5      # segundos para o programa de voz confirmar o mudo


class Ws:
    """O minimo de WebSocket para uma porta desta maquina: texto, ping e fim."""

    def __init__(self, url, prazo=5):
        h, _, p = url.split("://")[1].split("/")[0].partition(":")
        self.s = socket.create_connection((h, int(p or 80)), prazo)
        try:
            self.f, self._t = self.s.makefile("rb"), threading.Lock()
            self.s.sendall((f"GET / HTTP/1.1\r\nHost: {h}:{p}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Version: 13\r\n"
                            f"Sec-WebSocket-Key: {base64.b64encode(os.urandom(16)).decode()}\r\n\r\n").encode())
            if b" 101 " not in self.f.readline(500):
                raise OSError("a porta da voz recusou")
            while self.f.readline(2000) not in (b"\r\n", b""):
                pass
            self.s.settimeout(None)
        except BaseException:
            self.s.close()
            raise

    def manda(self, dados, op=1):
        m, n = os.urandom(4), len(dados)
        cab = bytes([0x80 | op]) + (bytes([0x80 | n]) if n < 126 else bytes([0x80 | 126]) + struct.pack("!H", n))
        with self._t:
            self.s.sendall(cab + m + bytes(b ^ m[i % 4] for i, b in enumerate(dados)))

    def _exato(self, n):
        b = self.f.read(n)
        if len(b) != n:
            raise OSError("a porta da voz fechou")
        return b

    def le(self):
        junto = b""
        while True:
            a, b = self._exato(2)
            n = b & 127
            n = struct.unpack("!H", self._exato(2))[0] if n == 126 else struct.unpack("!Q", self._exato(8))[0] if n == 127 else n
            if n > 1 << 20:
                raise OSError("mensagem grande demais")
            d, op = self._exato(n), a & 15
            if op == 8:
                raise OSError("a porta da voz fechou")
            if op == 9:
                self.manda(d, 10)
            elif op in (0, 1):
                junto += d
                if a & 0x80:
                    return junto.decode("utf8", "replace")

    def fecha(self):
        try:
            self.s.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self.s.close()


class VozLocal:
    def __init__(self, ao_mudar, ao_falhar=lambda t: None):
        self.ao_mudar, self.ao_falhar = ao_mudar, ao_falhar
        self.estados, self.ok, self._ws, self._aj, self._pedido = {}, False, None, None, 0
        self._t, self._veio = threading.RLock(), threading.Condition()
        for f, larga in ((self._mudo, self._sem_mudo), (self._demais, self._sem_demais)):
            threading.Thread(target=self._sempre, args=(f, larga), daemon=True).start()

    def _sempre(self, f, larga):
        while True:
            ini = time.monotonic()
            try:
                f()
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                pass
            larga()
            time.sleep(1 if time.monotonic() - ini > 10 else 3)

    # -- mudo: so vale o que o programa de voz confirma. Nunca mostrar "mudo" por suposicao
    def _mudo(self):
        ws = Ws(AVISOS)
        self._ws = ws
        while True:
            m = json.loads(ws.le())
            v = (m.get("data") or {}).get("muted") if m.get("event") in ("snapshot", "muted") else None
            if v is not None:
                with self._veio:
                    self.estados = {**self.estados, MUDO: {"entity_id": MUDO, "state": "on" if v else "off", "attributes": {}}}
                    self._veio.notify_all()
                self.ao_mudar(MUDO)

    def _sem_mudo(self):
        ws, self._ws = self._ws, None
        if ws:
            ws.fecha()
        with self._veio:
            tinha = MUDO in self.estados
            self.estados = {k: v for k, v in self.estados.items() if k != MUDO}
            self._veio.notify_all()
        if tinha:
            self.ao_mudar(MUDO)

    def mudo(self, sim):
        """Liga ou desliga e espera o programa de voz confirmar. -> deu certo?"""
        quer, ws = "on" if sim else "off", self._ws

        def vale():
            return (self.estados.get(MUDO) or {}).get("state") == quer
        try:
            if not ws:
                raise OSError
            ws.manda(json.dumps({"command": "mute_mic" if sim else "unmute_mic"}).encode())
            with self._veio:
                certo = self._veio.wait_for(vale, CONFIRMA)
        except OSError:
            return False
        return certo

    def _poe_mudo(self, sim, pedido):
        if not self.mudo(sim) and pedido == self._pedido:
            self.ao_falhar("Não consegui desligar o microfone do Quíron: ele pode estar ouvindo" if sim else "O programa de voz não respondeu")
            self.ao_mudar(MUDO)

    # -- volume, palavra, sensibilidade...
    def _demais(self):
        with socket.socket(socket.AF_UNIX) as s:
            s.settimeout(5); s.connect(SOQUETE); s.settimeout(None)
            self._aj = s
            with s.makefile("r", encoding="utf8") as f:
                for l in f:
                    d = json.loads(l)
                    if d.get("erro"):
                        self.ao_falhar(str(d["erro"])[:120])
                    novo = {DEMAIS[k]: {"entity_id": DEMAIS[k], "state": str(x["v"]), "attributes": {"options": x.get("ops") or [], "min": x.get("min", 0),
                                        "max": x.get("max", 1), "step": x.get("passo", 1)}} for k, x in d["estados"].items() if k in DEMAIS}
                    with self._veio:
                        self.estados = {**{k: v for k, v in self.estados.items() if k == MUDO}, **novo}
                    self.ok = True
                    self.ao_mudar(None)

    def _sem_demais(self):
        tinha, self.ok, self._aj = self.ok, False, None
        with self._veio:
            self.estados = {k: v for k, v in self.estados.items() if k == MUDO}
        if tinha:
            self.ao_mudar(None)

    # -- o mesmo jeito de casa_ha.HA
    def otimista(self, eid, **mudancas):
        if eid == MUDO:
            return
        with self._veio:
            if eid in self.estados:
                self.estados = {**self.estados, eid: {**self.estados[eid], **mudancas}}

    def servico(self, servico, dados):
        eid, svc = dados.get("entity_id"), servico.partition("/")[2]
        if eid == MUDO:
            with self._t:
                self._pedido += 1
                threading.Thread(target=self._poe_mudo, args=(svc == "turn_on", self._pedido), daemon=True).start()
            return
        v = dados.get("option") if svc == "select_option" else dados.get("value") if svc == "set_value" else svc == "turn_on"
        try:
            if eid not in DE or not self._aj:
                raise OSError
            with self._t:
                self._aj.sendall((json.dumps({"poe": DE[eid], "v": v}) + "\n").encode())
        except OSError:
            self.ao_falhar("O programa de voz não respondeu")
