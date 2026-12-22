"""
tela_pc - teclado, mouse e tela da caixinha pelo app do Windows (rotas /pc/entrada e /pc/tela do pc.py).

Entrada: o PC manda uma linha por gesto e aqui ela vira teclado e mouse virtuais do sway.
  e lado fracao   entra pela borda (lado em que a caixinha esta: direita, esquerda, cima, baixo)
  m dx dy         anda          a fx fy   vai para o ponto (fracoes da tela)
  b botao 0|1     botao         r dx dy   rolagem (120 = um passo)
  k tecla 0|1     tecla (codigo evdev)    l caps num   luzes do teclado do PC
  s               solta tudo    p         sinal de vida
  t "texto"       escreve       c "texto" area de transferencia   q   pede a area de transferencia
Daqui sai: "v fracao" (o mouse passou da borda, volta para o PC), "c texto", "p".
Se o PC some (6 s sem sinal), tudo que estava apertado e solto.
"""
import ctypes
import ctypes.util
import glob
import json
import os
import select
import socket
import subprocess
import tempfile
import threading
import time

AMB = {**os.environ, "XDG_RUNTIME_DIR": "/run/som", "WAYLAND_DISPLAY": "wayland-1"}
SILENCIO = 6
TEXTO_MAX = 200_000


class Falha(Exception):
    pass


def _liga(nome):
    """Soquete da interface 2.0 (Qt, sem sway) ou None quando e a interface antiga."""
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        s.settimeout(2)
        s.connect(os.path.join(AMB["XDG_RUNTIME_DIR"], nome))
        return s
    except OSError:
        s.close()
        return None


def qt():
    s = _liga("caixinha2.sock")
    if s:
        s.close()
    return bool(s)


def tela():
    """(largura, altura, giro) da tela ligada, no tamanho que o sway (ou a interface 2.0) usa."""
    if qt():
        with open("/run/som/tela2.json") as f:
            t = json.load(f)
        return t["w"], t["h"], t["giro"]
    for s in sorted(glob.glob("/run/som/sway-ipc.*.sock"), key=os.path.getmtime, reverse=True):
        r = subprocess.run(["swaymsg", "-t", "get_outputs", "-r"], env={**AMB, "SWAYSOCK": s}, capture_output=True, timeout=4)
        if r.returncode == 0:
            for o in json.loads(r.stdout):
                if o.get("active") and o["rect"]["width"]:
                    t = "".join(c for c in str(o.get("transform", "")) if c.isdigit())
                    return o["rect"]["width"], o["rect"]["height"], int(t or 0)
    raise Falha("A tela da caixinha está desligada")


class _Xkb:
    """Mapa do teclado (br, como no sway.conf) e as teclas modificadoras."""
    class Nomes(ctypes.Structure):
        _fields_ = [(n, ctypes.c_char_p) for n in ("rules", "model", "layout", "variant", "options")]

    def __init__(self, layout="br"):
        x = self.x = ctypes.CDLL(ctypes.util.find_library("xkbcommon") or "libxkbcommon.so.0")
        P, U = ctypes.c_void_p, ctypes.c_uint32
        for f, ret, args in (("xkb_context_new", P, [U]), ("xkb_keymap_new_from_names", P, [P, P, U]), ("xkb_state_new", P, [P]),
                             ("xkb_keymap_get_as_string", P, [P, U]), ("xkb_state_update_key", U, [P, U, U]),
                             ("xkb_state_serialize_mods", U, [P, U]), ("xkb_state_serialize_layout", U, [P, U]),
                             ("xkb_state_update_mask", U, [P] + [U] * 6), ("xkb_keymap_mod_get_index", U, [P, ctypes.c_char_p]),
                             ("xkb_state_unref", None, [P]), ("xkb_keymap_unref", None, [P]), ("xkb_context_unref", None, [P])):
            g = getattr(x, f)
            g.restype, g.argtypes = ret, args
        self.ctx = x.xkb_context_new(0)
        n = self.Nomes(None, None, layout.encode(), None, None)
        self.mapa = x.xkb_keymap_new_from_names(self.ctx, ctypes.byref(n), 0)
        if not self.mapa:
            raise Falha("Sem o mapa do teclado")
        self.est = x.xkb_state_new(self.mapa)
        p = x.xkb_keymap_get_as_string(self.mapa, 1)
        self.texto = ctypes.string_at(p) + b"\0"
        ctypes.CDLL(None).free(ctypes.c_void_p(p))
        self.caps, self.num = (1 << x.xkb_keymap_mod_get_index(self.mapa, m) for m in (b"Lock", b"Mod2"))

    def tecla(self, cod, on):
        self.x.xkb_state_update_key(self.est, cod + 8, 1 if on else 0)

    def luzes(self, caps, num):
        self.x.xkb_state_update_mask(self.est, 0, 0, (self.caps if caps else 0) | (self.num if num else 0), 0, 0, 0)

    def mods(self):
        return [self.x.xkb_state_serialize_mods(self.est, 1 << i) for i in range(3)] + [self.x.xkb_state_serialize_layout(self.est, 1 << 7)]

    def fecha(self):
        self.x.xkb_state_unref(self.est)
        self.x.xkb_keymap_unref(self.mapa)
        self.x.xkb_context_unref(self.ctx)


class Entrada:
    def __init__(self):
        from pywayland.client import Display
        from protocolos_pc.virtual_keyboard_unstable_v1 import ZwpVirtualKeyboardManagerV1
        from protocolos_pc.wayland import WlSeat
        from protocolos_pc.wlr_virtual_pointer_unstable_v1 import ZwlrVirtualPointerManagerV1
        self.w, self.h, self.giro = tela()
        self.x, self.y, self.lado = self.w / 2, self.h / 2, None
        self.teclas, self.botoes = set(), set()
        self.d = Display(os.path.join(AMB["XDG_RUNTIME_DIR"], AMB["WAYLAND_DISPLAY"]))
        self.d.connect()
        self.kb = None
        try:
            achou, reg = {}, self.d.get_registry()
            quero = {c.name: c for c in (ZwpVirtualKeyboardManagerV1, ZwlrVirtualPointerManagerV1, WlSeat)}

            def novo(r, nome, inter, versao):
                if inter in quero and inter not in achou:
                    achou[inter] = r.bind(nome, quero[inter], min(versao, quero[inter].version))
            reg.dispatcher["global"] = novo
            self.d.roundtrip()
            if len(achou) < 3:
                raise Falha("O sway não aceita teclado e mouse virtuais")
            seat = achou["wl_seat"]
            self.xkb = _Xkb()
            self.kb = achou[ZwpVirtualKeyboardManagerV1.name].create_virtual_keyboard(seat)
            with tempfile.TemporaryFile() as f:
                f.write(self.xkb.texto)
                f.flush()
                self.kb.keymap(1, f.fileno(), len(self.xkb.texto))
                self.d.roundtrip()
            self.pt = achou[ZwlrVirtualPointerManagerV1.name].create_virtual_pointer(seat)
            self.d.roundtrip()
        except BaseException:
            self.d.disconnect()
            raise

    @staticmethod
    def _t():
        return int(time.monotonic() * 1000) & 0xFFFFFFFF

    def _vai(self):
        # o sway gira o ponto absoluto junto com a tela: aqui vai o ponto desgirado (medido nos quatro giros)
        x, y, w, h = self.x, self.y, self.w, self.h
        if self.giro == 90:
            x, y, w, h = h - y, x, h, w
        elif self.giro == 180:
            x, y = w - x, h - y
        elif self.giro == 270:
            x, y, w, h = y, w - x, h, w
        self.pt.motion_absolute(self._t(), int(x * 16), int(y * 16), w * 16, h * 16)
        self.pt.frame()

    def _poe(self, x, y):  # x >= 1: no pixel 0 fica a faixa do Lan Mouse, que roubaria o ponteiro
        self.x, self.y = min(max(x, 1), self.w - 1), min(max(y, 0), self.h - 1)
        self._vai()

    def _mods(self):
        self.kb.modifiers(*self.xkb.mods())

    def solta(self):
        for c in list(self.teclas):
            self.tecla(c, False)
        for b in list(self.botoes):
            self.botao(b, False)

    def tecla(self, c, on):
        if not 0 < c < 768 or on == (c in self.teclas):
            return
        (self.teclas.add if on else self.teclas.discard)(c)
        self.kb.key(self._t(), c, int(on))
        self.xkb.tecla(c, on)
        self._mods()

    def botao(self, b, on):
        if not 0x110 <= b <= 0x117 or on == (b in self.botoes):
            return
        (self.botoes.add if on else self.botoes.discard)(b)
        self.pt.button(self._t(), b, int(on))
        if on:  # a central fecha o aviso aberto quando o clique e fora dele
            try:
                with open("/run/som/clique-pc", "w"):
                    pass
            except OSError:
                pass
        self.pt.frame()

    def linha(self, l):
        """Faz o que a linha pede; devolve o que responder ao PC."""
        op, _, resto = l.partition(" ")
        if op in ("t", "c"):
            txt = str(json.loads(resto))[:TEXTO_MAX]
            if op == "t" and txt:
                subprocess.run(["wtype", "-"], input=txt.encode(), env=AMB, timeout=30, stderr=subprocess.DEVNULL)
            elif op == "c":
                subprocess.run(["wl-copy", "--type", "text/plain;charset=utf-8"], input=txt.encode(), env=AMB, timeout=4,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return None
        v = resto.split()
        volta = None
        if op == "m":
            dx, dy = float(v[0]), float(v[1])
            nx, ny = self.x + dx, self.y + dy
            if self.lado and not self.botoes:  # arrastando nao sai pela borda
                fy, fx = min(max(ny / self.h, 0), 1), min(max(nx / self.w, 0), 1)
                saiu = {"direita": nx < 0, "esquerda": nx > self.w, "cima": ny > self.h, "baixo": ny < 0}[self.lado]
                if saiu:
                    volta = f"v {fy if self.lado in ('direita', 'esquerda') else fx:.4f}"
            self._poe(nx, ny)
            if volta:
                self.lado = None
                self.solta()
        elif op == "k":
            self.tecla(int(v[0]), v[1] == "1")
        elif op == "b":
            self.botao(int(v[0]), v[1] == "1")
        elif op == "a":
            self._poe(float(v[0]) * self.w, float(v[1]) * self.h)
        elif op == "r":
            for eixo, q in ((1, int(v[0])), (0, int(v[1]))):
                if q:
                    self.pt.axis_source(0)
                    self.pt.axis_discrete(self._t(), eixo, q / 120 * 15, int(q / 120) or (1 if q > 0 else -1))
                    self.pt.frame()
        elif op == "e":
            if v[0] not in ("direita", "esquerda", "cima", "baixo", "fica"):
                raise ValueError
            self.w, self.h, self.giro = tela()  # pode ter girado
            self.lado, f = (None if v[0] == "fica" else v[0]), min(max(float(v[1]), 0), 1)
            if self.lado:
                self._poe(*{"direita": (1, f * self.h), "esquerda": (self.w - 2, f * self.h),
                            "cima": (f * self.w, self.h - 2), "baixo": (f * self.w, 1)}[v[0]])
        elif op == "l":
            self.xkb.luzes(v[0] == "1", v[1] == "1")
            self._mods()
        elif op == "s":
            self.lado = None
            self.solta()
        elif op == "q":
            r = subprocess.run(["wl-paste", "--no-newline", "--type", "text"], env=AMB, capture_output=True, timeout=3)
            if r.returncode == 0:
                volta = "c " + json.dumps(r.stdout[:TEXTO_MAX].decode("utf8", "ignore"))
        elif op == "p":
            volta = "p"
        self.d.flush()
        self.d.dispatch(block=False)
        return volta

    def fecha(self):
        try:
            self.solta()
            self.kb.destroy()
            self.pt.destroy()
            self.d.roundtrip()
        except Exception:
            pass
        try:
            self.d.disconnect()
            self.xkb.fecha()
        except Exception:
            pass


class EntradaQt:
    """Interface 2.0: ela mesma move o ponteiro e digita; aqui as linhas so passam (nativo.cpp entende as mesmas)."""
    def __init__(self, h):
        self.s = _liga("entrada2.sock")
        if not self.s:
            raise Falha("A tela da caixinha está desligada")
        self.s.settimeout(None)
        self.h = h
        self.t = threading.Thread(target=self._volta, daemon=True)

    def _volta(self):  # "v fracao" e "p" vao para o PC assim que saem
        try:
            for l in self.s.makefile("rb"):
                self.h.wfile.write(l)
        except (OSError, ValueError):
            pass

    def linha(self, l):
        if not self.t.is_alive():
            self.t.start()
        self.s.sendall(l.encode() + b"\n")

    def fecha(self):
        try:
            self.s.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self.s.close()


def recebe(h):
    """Rota /pc/entrada: a conexao fica aberta, uma linha por gesto."""
    try:
        ent = EntradaQt(h) if qt() else Entrada()
    except Exception as e:
        return h._resp(503, {"erro": str(e) if isinstance(e, Falha) else "A tela da caixinha não respondeu"})
    h.close_connection = True
    try:
        h.connection.settimeout(SILENCIO)
        h.wfile.write(b"HTTP/1.1 101 Switching Protocols\r\nUpgrade: caixinha\r\nConnection: Upgrade\r\n\r\n")
        while True:
            l = h.rfile.readline(TEXTO_MAX * 6 + 16)
            if not l.endswith(b"\n"):
                break
            try:
                r = ent.linha(l.decode("utf8").rstrip("\r\n"))
            except (ValueError, IndexError, KeyError, Falha, subprocess.SubprocessError):
                continue
            if r is not None:
                h.wfile.write(r.encode() + b"\n")
    except (OSError, RuntimeError):
        pass
    finally:
        ent.fecha()


NVENC = ["-c", "h264_nvenc", "-p", "preset=p2", "-p", "tune=ull", "-p", "zerolatency=1", "-p", "rc=vbr", "-p", "cq=24", "-p", "g=240"]
X264 = ["-c", "libx264", "-p", "preset=ultrafast", "-p", "tune=zerolatency", "-p", "crf=24", "-p", "g=240"]
_video = {"n": 0, "modo": NVENC}


def _grava(modo):
    if qt():  # quadros crus 1280x720 da interface 2.0, codificados aqui
        s = _liga("tela2.sock")
        if not s:
            raise Falha("A tela da caixinha está desligada")
        s.settimeout(None)
        cod = ["nvh264enc", "preset=low-latency-hq", "zerolatency=true", "rc-mode=vbr", "bitrate=6000", "gop-size=240"] if modo is NVENC \
            else ["videoconvert", "!", "openh264enc", "complexity=low", "bitrate=5000000", "gop-size=240"]
        try:
            return subprocess.Popen(["gst-launch-1.0", "-q", "fdsrc", "fd=0", "blocksize=3686400", "!", "rawvideoparse", "format=rgba", "width=1280",
                                     "height=720", "framerate=30/1", "!", *cod, "!", "h264parse", "config-interval=-1", "!",
                                     "video/x-h264,stream-format=byte-stream,alignment=au", "!", "fdsink", "fd=1", "sync=false"], env=AMB, stdin=s,
                                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0)
        finally:
            s.close()
    return subprocess.Popen(["wf-recorder", *modo, "-x", "yuv420p", "-m", "h264", "-f", "pipe:1"], env=AMB, stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0)


def mostra(h):
    """Rota /pc/tela: a tela em H.264, sem fim. So manda quadro quando algo muda."""
    if _video["n"] >= 4:
        return h._resp(503, {"erro": "Muitas telas abertas ao mesmo tempo"})
    _video["n"] += 1
    p = None
    try:
        larg, alt, giro = tela()
        for modo in ([_video["modo"], X264] if _video["modo"] is not X264 else [X264]):
            p = _grava(modo)
            pronto = select.select([p.stdout], [], [], 4)[0]
            b = os.read(p.stdout.fileno(), 1 << 18) if pronto else b""
            if b:
                _video["modo"] = modo
                break
            p.kill()
            p.wait()
        if not b:
            return h._resp(503, {"erro": "A tela da caixinha não respondeu"})
        h.close_connection = True
        h.send_response(200)
        for k, v in (("Content-Type", "video/h264"), ("Connection", "close"), ("X-Tela", f"{larg} {alt} {giro}")):
            h.send_header(k, v)
        h.end_headers()
        s = h.connection
        s.settimeout(10)
        while b:
            h.wfile.write(b)
            while True:
                quem = select.select([p.stdout, s], [], [], 5)[0]
                if s in quem:
                    return  # o PC fechou
                if quem:
                    break
            b = os.read(p.stdout.fileno(), 1 << 18)
    except (OSError, socket.timeout, Falha, subprocess.SubprocessError) as e:
        if isinstance(e, Falha):
            h._resp(503, {"erro": str(e)})
    finally:
        _video["n"] -= 1
        if p and p.poll() is None:
            p.terminate()
            try:
                p.wait(2)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
