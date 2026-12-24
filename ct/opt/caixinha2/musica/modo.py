"""Modo Musica: o som que esta saindo (para as cenas acompanharem) e as cores da capa. O desenho fica em qml/modomusica.
So escuta o som enquanto a tela esta aberta e tocando: fechada, nao gasta nada."""
import ctypes
import io
import ipaddress
import os
import re
import shlex
import socket
import subprocess
import threading
import time
import urllib.request

from PySide6.QtCore import Property, QObject, Qt, Signal, Slot
from PySide6.QtGui import QMatrix4x4

from nucleo import ytmusic

LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "libespectro.so")
FONTE = os.environ.get("CX_MUS_FONTE", "parec -d @DEFAULT_MONITOR@ --raw --format=s16le --rate=24000 --channels=1 --latency-msec=25 --client-name=modo-musica")
PORTA = int(os.environ.get("CX_MUS_PORTA", "8094"))       # UDP: a telinha pede o ritmo aqui (telinha/src/modo_musica.cpp)
SEM_CAPA = ["#ff8f70", "#ff3d7f", "#7a3cff", "#1a0b3d"]


def capa_grande(url, titulo):
    """O YT Music entrega a tela uma capa de 120 pontos, que no disco aparece quadriculada. A de verdade vem da API dele."""
    for _ in range(4):
        s = ytmusic.ytm("GET", "/api/v1/song") or {}
        g = str(s.get("imageSrc") or "")
        if g and s.get("title") == titulo:
            return re.sub(r"=w\d+-h\d+", "=w960-h960", g) if "googleusercontent.com" in g else g
        time.sleep(.6)          # a musica acabou de trocar: a API ainda conta a anterior
    return ""


def cores(dados):
    """As tres cores mais fortes da capa, separadas entre si, e uma escura. A telinha faz a mesma conta (modo_musica.cpp)."""
    import colorsys
    from PIL import Image
    im = Image.open(io.BytesIO(dados)).convert("RGB").resize((40, 40))
    soma = [[0.0] * 4 for _ in range(12)]
    for r, g, b in (im.getdata()):
        h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        if s < .18 or v < .15:
            continue
        c, w = soma[int(h * 12) % 12], s * v
        for i, x in enumerate((r / 255 * w, g / 255 * w, b / 255 * w, w)):
            c[i] += x
    tudo, esc = sum(c[3] for c in soma), []
    while len(esc) < 3:
        k = [i for i in range(12) if soma[i][3] > max(1, tudo * .02) and all(min(abs(i - e), 12 - abs(i - e)) >= 2 for e in esc)]
        if not k:
            break
        esc.append(max(k, key=lambda i: soma[i][3]))
    if not esc:
        return SEM_CAPA         # capa em preto e branco
    hs = [colorsys.rgb_to_hsv(*(x / soma[i][3] for x in soma[i][:3])) for i in esc]
    for giro in (-34 / 360, 40 / 360)[len(hs) - 1:]:      # capa de uma cor so: vizinhas dela
        hs.append(((hs[0][0] + giro) % 1, hs[0][1], hs[0][2]))
    c = [colorsys.hsv_to_rgb(h, min(.88, max(.52, s)), max(.82 if i == 2 else .96, v)) for i, (h, s, v) in enumerate(hs)]
    c.append(tuple(x * .2 for x in c[2]))
    return ["#%02x%02x%02x" % tuple(round(x * 255) for x in y) for y in c]


class Modo(QObject):
    mudou = Signal()
    pronta = Signal(str, "QVariantList")      # endereco da capa, cores dela
    grande = Signal(str, str)                 # endereco da capa, endereco da mesma capa em tamanho grande
    _achou = Signal(str, str)
    _fora = Signal(str, "QVariantList")
    _volta = Signal(object)

    def __init__(self, cx):
        super().__init__(cx)
        self._aberto, self._cena, self._proc, self._ja = False, 0, None, {}
        self._saida = (ctypes.c_float * 130)()
        self._lib = None
        self._udp, self._quem, self._quem_ate, self._foi = None, None, 0, 0
        self._fora.connect(self._chegou, Qt.QueuedConnection)
        self._achou.connect(self.grande, Qt.QueuedConnection)
        self._volta.connect(self._de_novo, Qt.QueuedConnection)

    # -- estado: quem muda e a tela (ModoMusica.qml); a telinha acompanha (acoes/telinha.py)
    def _poe_aberto(self, v):
        if v != self._aberto:
            self._aberto = v
            if not v and self._udp:
                self._udp.close()
                self._udp = None
            self.mudou.emit()

    def _poe_cena(self, v):
        if v != self._cena:
            self._cena = v
            self.mudou.emit()

    # -- som
    @Slot(bool)
    def escuta(self, sim):
        if sim and not self._proc:
            if not self._lib:
                self._lib = ctypes.CDLL(LIB)
                self._lib.es_passo.argtypes = [ctypes.c_float, ctypes.c_float, ctypes.c_void_p]
                self._lib.es_poe.argtypes = [ctypes.c_char_p, ctypes.c_int]
                self._lib.es_zera()
            try:
                self._proc = subprocess.Popen(shlex.split(FONTE), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            except OSError as e:
                print("modo musica:", e, flush=True)
                return
            threading.Thread(target=self._le, args=(self._proc,), daemon=True).start()
        elif not sim and self._proc:
            p, self._proc = self._proc, None
            p.terminate()

    def _de_novo(self, p):
        if self._proc is p:
            self._proc = None
            self.escuta(True)

    def _le(self, p):
        fd, resto = p.stdout.fileno(), b""
        while True:
            b = os.read(fd, 4096)
            if not b:
                break
            b = resto + b
            n = len(b) // 2
            resto = b[n * 2:]
            self._lib.es_poe(b[:n * 2], n)
        p.stdout.close()
        p.wait()
        if self._proc is p:         # caiu sozinho (trocou a saida de som): tenta de novo
            time.sleep(1)
            self._volta.emit(p)

    @Slot(float, float, result="QVariantList")
    def passo(self, d, vida):
        """Um quadro: 8 matrizes com as 64 faixas e os 64 picos, o grave e se foi batida."""
        if not self._lib:
            return []
        s = self._saida
        self._lib.es_passo(d, vida, s)
        self._ritmo(s)
        # a matriz recebe linha por linha e o shader le coluna por coluna
        return [QMatrix4x4([s[k + c * 4 + r] for r in range(4) for c in range(4)]) for k in range(0, 128, 16)] + [s[128], s[129] > 0]

    # -- a telinha se mexe com o mesmo som: ate 30 vezes por segundo, so enquanto ela pede. UDP: atrasou, vale o proximo
    def _ritmo(self, s):
        agora = time.monotonic()
        if not PORTA or not self._aberto or agora - self._foi < .030:
            return
        self._foi = agora
        try:
            if not self._udp:
                self._udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                self._udp.setblocking(False)
                self._udp.bind(("", PORTA))
            while True:
                try:
                    d, de = self._udp.recvfrom(64)
                except BlockingIOError:
                    break
                if d == b"ritmo" and ipaddress.ip_address(de[0]).is_private:
                    self._quem, self._quem_ate = de, agora + 4
            if agora < self._quem_ate:
                self._udp.sendto(bytes(min(255, max(0, int(x * 255))) for x in s[:64]), self._quem)
        except OSError as e:
            if self._foi_erro != str(e):
                self._foi_erro = str(e)
                print("modo musica, ritmo:", e, flush=True)
    _foi_erro = ""

    # -- capa
    @Slot(str, str)
    def capa(self, url, titulo):
        if ".org.chromium." in url:
            threading.Thread(target=self._maior, args=(url, titulo), daemon=True).start()
        if url in self._ja:
            return self._fora.emit(url, self._ja[url])

        def f():
            c = SEM_CAPA
            try:
                if url:
                    with urllib.request.urlopen(url, timeout=8) as r:
                        c = cores(r.read())
            except Exception as e:
                print("modo musica, capa:", type(e).__name__, flush=True)
            self._fora.emit(url, c)
        threading.Thread(target=f, daemon=True).start()

    def _maior(self, url, titulo):
        try:
            g = capa_grande(url, titulo)
            if g:
                self._achou.emit(url, g)
        except Exception as e:      # app fechado, ou a musica e de outro programa: fica a pequena
            print("modo musica, capa grande:", type(e).__name__, flush=True)

    def _chegou(self, url, c):
        if len(self._ja) > 60:
            self._ja.clear()
        self._ja[url] = c
        self.pronta.emit(url, c)

    escutando = Property(bool, lambda s: bool(s._proc), lambda s, v: s.escuta(v), notify=mudou)
    aberto = Property(bool, lambda s: s._aberto, _poe_aberto, notify=mudou)
    cena = Property(int, lambda s: s._cena, _poe_cena, notify=mudou)
