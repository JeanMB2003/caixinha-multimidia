"""A faixa que esta tocando vai para o Home Assistant e para a telinha (caixinha_bt.py publica); os botoes deles voltam por aqui."""
import base64
import io
import json
import threading
import time
import urllib.request

from gi.repository import GLib

from nucleo.conexoes import conexao

API = conexao("MA_URL", "http://127.0.0.1:8095").rstrip("/")


def manda(comando, valor=""):
    """Pede algo ao caixinha_bt.py, fora da linha da tela."""
    def f():
        try:
            q = urllib.request.Request(API + "/comando", data=json.dumps({"comando": comando, "valor": valor}).encode(),
                                       headers={"Content-Type": "application/json"}, method="POST")
            urllib.request.urlopen(q, timeout=6).read()
        except Exception as e:
            print("midia:", comando, type(e).__name__, flush=True)
    threading.Thread(target=f, daemon=True).start()


def _jpeg(dados):
    """Capa 120x120, que e o que cabe na telinha."""
    from PIL import Image, ImageOps
    im = ImageOps.fit(Image.open(io.BytesIO(dados)).convert("RGB"), (120, 120))
    for q in (80, 60, 40):
        b = io.BytesIO(); im.save(b, "JPEG", quality=q)
        if b.tell() < 24000:
            break
    return b.getvalue()


class Midia:
    def __init__(self, cx):
        self.cx, self.t, self.url, self.em, self.pos = cx, None, None, 0, 0
        cx.musicaMudou.connect(self._mudou)
        threading.Thread(target=self._ouve, daemon=True).start()

    def _mudou(self):
        p = self.cx.mpris.players.get(self.cx.mpris.atual() or "", {})
        t = {"player": p.get("nome", ""), "estado": p.get("estado", "Stopped"), "titulo": p.get("titulo", ""), "artista": p.get("artista", "")}
        pos, dur = self.cx._musica.get("pos", 0), self.cx._musica.get("dur", 0)
        anda = time.time() - self.em if t["estado"] == "Playing" else 0
        if t != self.t or abs(pos - self.pos - anda) > 3:   # mudou a faixa ou alguem arrastou a barra
            self.t, self.em, self.pos = t, time.time(), pos
            manda("tocando", {**t, "pos": pos, "dur": dur})
        if p.get("capa", "") != self.url:
            self.url = p.get("capa", "")
            threading.Thread(target=self._capa, args=(self.url,), daemon=True).start()

    def de_novo(self):
        """O caixinha_bt.py reiniciou e esqueceu a faixa."""
        self.t = self.url = None
        self._mudou()

    def _capa(self, url):
        jpeg = b""
        try:
            if url:
                with urllib.request.urlopen(url, timeout=8) as r:
                    jpeg = _jpeg(r.read())
        except Exception as e:
            print("capa:", type(e).__name__, flush=True)
        if url == self.url:
            manda("capa", {"url": url, "jpeg": base64.b64encode(jpeg).decode()})

    def _ouve(self):
        while True:
            try:
                with urllib.request.urlopen(API + "/midia?espera=25", timeout=35) as r:
                    for m in json.loads(r.read()).get("comandos", []):
                        GLib.idle_add(lambda m=m: (self.cx.mpris.chama(m), False)[1])
            except Exception:
                time.sleep(3)
