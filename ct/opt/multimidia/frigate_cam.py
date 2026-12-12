"""
frigate_cam - app Cameras da central (Frigate), igual ao do app Casa do PC:
 Ao vivo (video RTSP do go2rtc com som, PTZ, tela cheia, PiP), Historico, Revisao, Explorar, Exportar.

 - PaginaCameras: a pagina do app. modo "cheia" (tela toda) ou "dividida" (metade da tela: colunas
   video | PTZ e os botoes embaixo).
 - Foto: imagem que se atualiza sozinha (latest.jpg) enquanto esta na tela - card do inicio, carrossel do
   relogio e botao de camera do painel Casa. Video de verdade so dentro do app / PiP / tela cheia.
 - PTZ: comandos MQTT "frigate/<camera>/ptz" (MOVE_*/ZOOM_*/STOP), como no app do PC.
Config: /etc/multimidia/frigate.env (FRIGATE_URL, FRIGATE_RTSP); preferencias: /var/lib/multimidia/cameras.json
"""
import json
import math
import os
import queue
import threading
import time
import urllib.request

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gdk, Gio, GLib, Gtk, Pango  # noqa: E402
import tema  # noqa: E402

# video ao vivo pelo GStreamer direto (gir1.2-gstreamer-1.0 + gstreamer1.0-gtk4): da para jogar fora os quadros
# antes do 1o quadro-chave. Sem esses pacotes, cai no Gtk.MediaFile (que nao deixa mexer no pipeline).
try:
    gi.require_version("Gst", "1.0")
    from gi.repository import Gst  # noqa: E402
    Gst.init(None)
    _GST = Gst.ElementFactory.find("gtk4paintablesink") is not None
except (ValueError, ImportError):
    Gst, _GST = None, False

ENV = "/etc/multimidia/frigate.env"
PREFS = "/var/lib/multimidia/cameras.json"
MQTT_ENV = "/etc/caixinha/mqtt.env"
FUSO = "America/Sao_Paulo"


def _le_env(caminho):
    out = {}
    try:
        for linha in open(caminho, encoding="utf8"):
            k, _, v = linha.strip().partition("=")
            if k and not k.startswith("#"):
                out[k.strip()] = v.strip().strip('"').strip("'")
    except OSError:
        pass
    return out


_E = _le_env(ENV)
BASE = (_E.get("FRIGATE_URL") or "http://192.168.3.98:5000").rstrip("/")
RTSP = (_E.get("FRIGATE_RTSP") or "rtsp://192.168.3.98:8554").rstrip("/")


def url(caminho):
    return BASE + caminho


def api(caminho, timeout=8):
    try:
        with urllib.request.urlopen(url(caminho), timeout=timeout) as r:
            return json.loads(r.read())
    except Exception as e:
        print("frigate:", caminho, e, flush=True)
        return None


def post(caminho, dados=None):
    try:
        req = urllib.request.Request(url(caminho), data=json.dumps(dados or {}).encode(), method="POST",
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.loads(r.read() or b"{}")
    except Exception as e:
        print("frigate post:", caminho, e, flush=True)
        return None


def em_thread(f, pronto=None):
    """Roda f() fora da tela e entrega o resultado em pronto(res) na thread da tela."""
    def _t():
        res = f()
        if pronto:
            GLib.idle_add(lambda: (pronto(res), False)[1])
    threading.Thread(target=_t, daemon=True).start()


def baixa_textura(u, pronto, timeout=8):
    def f():
        try:
            with urllib.request.urlopen(u, timeout=timeout) as r:
                return Gdk.Texture.new_from_bytes(GLib.Bytes.new(r.read()))
        except Exception:
            return None
    em_thread(f, pronto)


# ---------------------------------------------------------------- cameras (lidas do Frigate)
class Cameras:
    """Lista de cameras, quais movem (PTZ) e os streams do go2rtc; carrega em segundo plano."""
    nomes, ptz, streams, versao = [], {}, set(), ""
    _ouvintes = []
    pronto = False  # lista lida do Frigate (antes disso nao toca video nenhum)
    _aquecendo = False

    @classmethod
    def carrega(cls):
        def f():
            c = api("/api/config")
            if not c:
                return None  # Frigate ainda fora do ar (a caixinha ligou antes dele)
            nomes = list((c.get("cameras") or {}).keys())
            streams = set(((c.get("go2rtc") or {}).get("streams") or {}).keys())
            ptz = {}
            for n in nomes:
                info = api(f"/api/{n}/ptz/info", 5) or {}
                ptz[n] = info.get("features") or []
            st = api("/api/stats") or {}  # a versao vem daqui
            return nomes, ptz, streams, (st.get("service") or {}).get("version", "")
        def pronto(res):
            if res is None:  # tenta de novo ate o Frigate subir (antes: desistia e ficava sem lista para sempre)
                GLib.timeout_add_seconds(10, lambda: (cls.carrega(), False)[1])
                return
            cls.nomes, cls.ptz, cls.streams, cls.versao = res
            cls.pronto = True
            for o in list(cls._ouvintes):
                o()
            cls._aquece()
            if not cls._aquecendo:
                cls._aquecendo = True
                GLib.timeout_add_seconds(15, lambda: (cls._aquece(), True)[1])
        em_thread(f, pronto)

    @classmethod
    def _aquece(cls):
        """Foto recente de cada camera na memoria: onde a camera aparecer, ja abre com imagem (nunca preto)."""
        for n in cls.nomes:
            baixa_textura(url(f"/api/{n}/latest.jpg?h=360"),
                          lambda t, n=n: t is not None and Foto._cache.__setitem__(n, t), timeout=6)

    @classmethod
    def ouvir(cls, f):
        cls._ouvintes.append(f)

    @classmethod
    def stream(cls, cam, leve=False):
        """URL RTSP do go2rtc (com som). Sempre o substream quando existe: o principal da garagem e H.265, que o
        hardware da Intel nao decodifica (e por software pesa demais); os substreams sao H.264 (hardware).
        None enquanto a lista do Frigate nao chegou: sem ela nao da para saber se existe o _sub, e o principal
        (H.265 2304x1296 por software) no boot afogava a caixinha e derrubava o Moonlight."""
        if not cam or not cls.pronto:
            return None
        s = f"{cam}_sub" if f"{cam}_sub" in cls.streams else cam
        # rtspt:// = RTSP por TCP no GStreamer: por UDP perdia pacotes e a imagem ficava verde/quebrada
        return f"{RTSP.replace('rtsp://', 'rtspt://', 1)}/{s}"

    @staticmethod
    def nome(cam):
        return cam.replace("_", " ").title()


# ---------------------------------------------------------------- preferencias (card do inicio)
def prefs():
    try:
        return json.load(open(PREFS))
    except (OSError, ValueError):
        return {"inicio": [], "card_oculto": False}


def salva_prefs(p):
    try:
        tmp = PREFS + ".tmp"
        with open(tmp, "w") as f:
            json.dump(p, f)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, PREFS)
    except OSError as e:
        print("cameras prefs:", e, flush=True)


# ---------------------------------------------------------------- PTZ por MQTT (um cliente so, em fila)
class PTZ:
    _fila = None

    @classmethod
    def manda(cls, cam, cmd):
        if cls._fila is None:
            cls._fila = queue.Queue()
            threading.Thread(target=cls._laco, daemon=True).start()
        cls._fila.put((cam, cmd))

    @classmethod
    def _laco(cls):
        import paho.mqtt.client as mqtt
        while not (e := _le_env(MQTT_ENV)).get("MQTT_HOST"):  # ainda sem MQTT no app Conexoes
            time.sleep(30)
        c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="caixinha-central-ptz")
        if e.get("MQTT_USER"):
            c.username_pw_set(e["MQTT_USER"], e.get("MQTT_PASS"))
        c.connect_async(e["MQTT_HOST"], int(e.get("MQTT_PORT") or "1883"), keepalive=30)
        c.loop_start()
        while True:
            cam, cmd = cls._fila.get()
            c.publish(f"frigate/{cam}/ptz", cmd)


# ---------------------------------------------------------------- foto que se atualiza (barata)
class Foto(Gtk.Picture):
    """latest.jpg da camera a cada `periodo` s, so enquanto aparece na tela."""

    def __init__(self, cam=None, periodo=2.0, altura=360):
        super().__init__(can_shrink=True, content_fit=Gtk.ContentFit.COVER)
        self.cam, self.periodo, self.altura = cam, periodo, altura
        if cam in Foto._cache:
            self.set_paintable(Foto._cache[cam])
        self._job = None
        self._baixando = False
        self.add_css_class("cam-foto")
        self.connect("map", lambda *_: self._liga())
        self.connect("unmap", lambda *_: self._desliga())

    _cache = {}  # camera -> ultima imagem: qualquer lugar que abre a camera ja mostra algo (nada de quadro preto)

    def troca(self, cam):
        self.cam = cam
        self.set_paintable(Foto._cache.get(cam))
        self._puxa()

    def _liga(self):
        if self.cam and self.get_paintable() is None and self.cam in Foto._cache:
            self.set_paintable(Foto._cache[self.cam])
        self._puxa()
        if not self._job:
            self._job = GLib.timeout_add(int(self.periodo * 1000), lambda: (self._puxa(), True)[1])

    def _desliga(self):
        if self._job:
            GLib.source_remove(self._job)
            self._job = None

    def _puxa(self):
        if not self.cam or self._baixando:
            return
        self._baixando = True
        cam = self.cam

        def pronto(tex):
            self._baixando = False
            if tex:
                Foto._cache[cam] = tex
            if tex and cam == self.cam:
                self.set_paintable(tex)
        baixa_textura(url(f"/api/{cam}/latest.jpg?h={self.altura}"), pronto, timeout=6)


class Video:
    """O video ao vivo de UMA camera, compartilhado por todas as telas (card do inicio, carrossel, painel Casa,
    app Cameras, PiP, tela cheia): abriu num lugar, ja esta carregado nos outros (mesmo decodificador, sem
    abrir outra conexao RTSP).
     - Enquanto alguma tela usa (usa/solta), fica tocando. Quando a ultima solta, continua por MANTER s
       (5 min) e so entao para: sair da camera e voltar logo nao recomeca do zero.
     - O RTSP comeca no meio de um GOP: os quadros antes do 1o quadro-chave nao tem referencia e saiam
       verdes/borrados. Aqui eles sao descartados ANTES do decodificador; o video so aparece com o
       primeiro quadro bom (aviso(paintable)). Caiu/erro: aviso(None) e tenta de novo em 10 s.
    """
    MANTER = 300
    _todos = {}

    @classmethod
    def de(cls, cam):
        v = cls._todos.get(cam)
        if v is None:
            v = cls._todos[cam] = cls(cam)
        return v

    def __init__(self, cam):
        self.cam = cam
        self.donos = {}  # widget/objeto -> aviso(paintable ou None)
        self.pipe = self.media = self.paintable = None
        self.pronto, self.mudo = False, True
        self._fim = self._retry = 0

    # ------------------------------------------------ quem usa
    def usa(self, dono, aviso):
        self.donos[dono] = aviso
        if self._fim:
            GLib.source_remove(self._fim)
            self._fim = 0
        if self.pipe is None and self.media is None:
            self._abre()
        elif self.pronto:
            aviso(self.paintable)

    def solta(self, dono):
        if self.donos.pop(dono, None) is None:
            return
        if not self.donos and not self._fim:
            self._fim = GLib.timeout_add_seconds(self.MANTER, self._expira)

    def _expira(self):
        self._fim = 0
        if not self.donos:
            self._fecha()
        return False

    def set_mudo(self, mudo):
        self.mudo = mudo
        if self.pipe is not None:
            self.pipe.set_property("mute", mudo)
        elif self.media is not None:
            self.media.set_muted(mudo)

    def _avisa(self):
        p = self.paintable if self.pronto else None
        for f in list(self.donos.values()):
            f(p)

    # ------------------------------------------------ abrir / fechar
    def _abre(self):
        uri = Cameras.stream(self.cam)
        if not uri:  # lista do Frigate ainda nao chegou / Frigate fora do ar
            self._de_novo(5)
            return
        self.pronto = False
        (self._abre_gst if _GST else self._abre_media)(uri)

    def _abre_gst(self, uri):
        sink = Gst.ElementFactory.make("gtk4paintablesink", None)
        pipe = Gst.ElementFactory.make("playbin", None)
        pipe.set_property("uri", uri)
        pipe.set_property("video-sink", sink)
        pipe.set_property("mute", self.mudo)
        pipe.connect("source-setup", lambda _p, src: src.find_property("latency") and src.set_property("latency", 200))
        pipe.connect("element-setup", self._elemento)
        sink.get_static_pad("sink").add_probe(Gst.PadProbeType.BUFFER, self._primeiro, pipe)
        bus = pipe.get_bus()
        bus.add_signal_watch()
        bus.connect("message", self._mensagem, pipe)
        self.pipe, self.paintable = pipe, sink.get_property("paintable")
        pipe.set_state(Gst.State.PLAYING)

    @staticmethod
    def _elemento(_playbin, el):
        """Decodificador de video criado: descarta tudo ate o 1o quadro-chave (no maximo 6 s, por seguranca)."""
        f = el.get_factory()
        klass = f.get_metadata("klass") if f else ""
        if "Decoder" not in klass or "Video" not in klass:
            return
        t0 = time.monotonic()

        def ate_chave(_pad, info):
            buf = info.get_buffer()
            if buf is not None and buf.has_flags(Gst.BufferFlags.DELTA_UNIT) and time.monotonic() - t0 < 6:
                return Gst.PadProbeReturn.DROP
            return Gst.PadProbeReturn.REMOVE  # quadro-chave: passa e o filtro sai do caminho
        el.get_static_pad("sink").add_probe(Gst.PadProbeType.BUFFER, ate_chave)

    def _primeiro(self, _pad, _info, pipe):
        def ok():
            if pipe is self.pipe and not self.pronto:
                self.pronto = True
                self._avisa()
            return False
        GLib.idle_add(ok)
        return Gst.PadProbeReturn.REMOVE

    def _mensagem(self, _bus, msg, pipe):
        if pipe is not self.pipe:
            return
        if msg.type == Gst.MessageType.ERROR:
            print("camera:", self.cam, msg.parse_error()[0].message, flush=True)
        elif msg.type != Gst.MessageType.EOS:
            return
        self._fecha()
        self._de_novo(10)

    def _abre_media(self, uri):
        media = Gtk.MediaFile.new_for_file(Gio.File.new_for_uri(uri))
        self.media, self.paintable = media, media
        media.set_muted(self.mudo)
        media.play()
        ini = {"t": None, "t0": time.time()}

        def confere():  # sem GStreamer direto: so da para esperar passar o trecho quebrado do comeco
            if self.media is not media:
                return False
            if media.get_error() or (ini["t"] is None and time.time() - ini["t0"] > 20):
                print("camera:", self.cam, media.get_error() or "nao comecou em 20 s", flush=True)
                self._fecha()
                self._de_novo(10)
                return False
            if media.is_prepared() and media.get_intrinsic_width() > 0 and media.get_playing():
                ini["t"] = ini["t"] or time.time()
                if time.time() - ini["t"] >= 1.2:
                    self.pronto = True
                    self._avisa()
                    return False
            return True
        GLib.timeout_add(150, confere)

    def _fecha(self):
        if self.pipe is not None:
            pipe, self.pipe = self.pipe, None
            pipe.get_bus().remove_signal_watch()
            pipe.set_state(Gst.State.NULL)
        if self.media is not None:
            self.media.pause()
            self.media.clear()
            self.media = None
        self.paintable, self.pronto = None, False
        self._avisa()

    def _de_novo(self, s):
        if self._retry:
            return

        def vai():
            self._retry = 0
            if self.donos and self.pipe is None and self.media is None:
                self._abre()
            return False
        self._retry = GLib.timeout_add_seconds(s, vai)


class AoVivo(Gtk.Overlay):
    """Video ao vivo de verdade (o Video compartilhado da camera), so enquanto aparece na tela. Embaixo fica a
    foto atual; o video entra por cima quando chega o primeiro quadro bom."""

    def __init__(self, cam=None, fixo=None):
        super().__init__()
        self.cam, self._v = cam, None
        self.fixo = fixo  # (w, h): tamanho fixo (a foto/video nao pede o tamanho da imagem e nao estica o layout)
        if fixo:
            self.set_overflow(Gtk.Overflow.HIDDEN)
        self.foto = Foto(cam, periodo=5.0, altura=360)
        self.set_child(self.foto)
        self.pic = Gtk.Picture(can_shrink=True, content_fit=Gtk.ContentFit.COVER)
        self.pic.add_css_class("cam-foto")
        self.pic.set_opacity(0)
        self.add_overlay(self.pic)
        self.connect("map", lambda *_: self._liga())
        self.connect("unmap", lambda *_: self._desliga())

    def do_measure(self, orient, for_size):
        if self.fixo:
            v = self.fixo[0] if orient == Gtk.Orientation.HORIZONTAL else self.fixo[1]
            return v, v, -1, -1
        return Gtk.Overlay.do_measure(self, orient, for_size)

    def troca(self, cam):
        if cam == self.cam:
            return
        self.cam = cam
        self.foto.troca(cam)
        if self.get_mapped():
            self._liga()

    def _liga(self):
        self._desliga()
        if not self.cam:
            return
        self._v = Video.de(self.cam)
        self._v.usa(self, self._mostra)

    def _mostra(self, paintable):
        self.pic.set_paintable(paintable)
        self.pic.set_opacity(1 if paintable else 0)

    def _desliga(self):
        v = getattr(self, "_v", None)
        if v:
            v.solta(self)
            self._v = None
        self.pic.set_opacity(0)
        self.pic.set_paintable(None)


def gesto_cartao(widget, ao_tocar, ao_passar):
    """Um gesto so (antes eram dois e soltar o dedo depois de deslizar contava como toque, abrindo a camera):
    deslizou para o lado -> ao_passar(+1/-1); tocou parado -> ao_tocar(); bolinha do mouse -> ao_passar."""
    g = Gtk.GestureDrag()

    def fim(_g, dx, dy):
        if abs(dx) > 40 and abs(dx) > abs(dy):
            ao_passar(-1 if dx > 0 else 1)
        elif abs(dx) < 12 and abs(dy) < 12 and ao_tocar:
            ao_tocar()
    g.connect("drag-end", fim)
    widget.add_controller(g)
    rodinha(widget, ao_passar)


def rodinha(widget, ao_passar):
    """Bolinha do mouse passa para o proximo/anterior (um passo por giro, sem disparar varios de uma vez)."""
    sc = Gtk.EventControllerScroll(flags=Gtk.EventControllerScrollFlags.BOTH_AXES |
                                   Gtk.EventControllerScrollFlags.DISCRETE)
    ult = {"t": 0}

    def gira(_c, dx, dy):
        d = dy if abs(dy) >= abs(dx) else dx
        if d == 0 or time.time() - ult["t"] < 0.25:
            return True
        ult["t"] = time.time()
        ao_passar(1 if d > 0 else -1)
        return True
    sc.connect("scroll", gira)
    sc.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)  # antes de qualquer filho com rolagem propria
    widget.add_controller(sc)


def selo_ao_vivo(texto="AO VIVO"):
    l = Gtk.Label(label="● " + texto, halign=Gtk.Align.START, valign=Gtk.Align.START, margin_start=10, margin_top=8)
    l.add_css_class("cam-aovivo")
    return l


def bt(icone, cb, *classes):
    b = Gtk.Button()
    lb = Gtk.Label(label=icone)
    lb.add_css_class("icone")
    b.set_child(lb)
    b.add_css_class("redondo")
    for c in classes:
        b.add_css_class(c)
    b.connect("clicked", lambda *_: cb())
    b.set_valign(Gtk.Align.CENTER)
    return b


def pil(texto, cb, *classes):
    b = Gtk.Button(label=texto)
    b.add_css_class("cam-pil")
    for c in classes:
        b.add_css_class(c)
    b.connect("clicked", lambda *_: cb())
    return b


def limpa(w):
    c = w.get_first_child()
    while c:
        p = c.get_next_sibling()
        w.remove(c)
        c = p


def hora(ts):
    return time.strftime("%d/%m %H:%M", time.localtime(ts))


CSS = """
.cam-pagina { color: white; }  /* fundo: .pagina-vidro (tema.py) */
.cam-titulo { font-size: 28px; font-weight: 600; }
.cam-sub { font-size: 14px; color: alpha(white, 0.7); }
.cam-aovivo { background: alpha(black, 0.55); border-radius: 999px; padding: 2px 10px; font-size: 12px; font-weight: 700; }
.cam-video { background: black; border-radius: 16px; }
.cam-foto { border-radius: 14px; background: black; }
.cam-pil { border-radius: 999px; padding: 6px 16px; background: alpha(white, 0.10); border: none; box-shadow: none;
           color: white; font-size: 15px; min-height: 0; }
.cam-pil.ativo { background: #6CCBFF; color: #0A2A4D; font-weight: 700; }
.cam-nav { background: alpha(white, 0.06); border-radius: 22px; padding: 6px; }
.cam-nav button { background: none; border: none; box-shadow: none; color: alpha(white, 0.7); padding: 6px 4px; }
.cam-nav button.ativo { color: #6CCBFF; }
.cam-nav .icone { font-size: 30px; }
.cam-nav .rot { font-size: 14px; }
.cam-item { background: alpha(white, 0.06); border-radius: 16px; padding: 8px; border: none; box-shadow: none; color: white; }
.cam-item .cam-foto { border-radius: 10px; }
.cam-item-tit { font-size: 15px; font-weight: 600; }
.cam-item-sub { font-size: 12px; color: alpha(white, 0.65); }
.cam-hora { border-radius: 12px; background: alpha(white, 0.06); border: none; box-shadow: none; color: alpha(white, 0.4);
            font-size: 16px; min-height: 44px; }
.cam-hora.tem { background: alpha(#6CCBFF, 0.25); color: white; }
.cam-hora.tem.muito { background: alpha(#6CCBFF, 0.55); }
.cam-tela-cheia { background: black; }
.cam-pip { background: black; border-radius: 14px; }
"""


# ---------------------------------------------------------------- controle PTZ (circulo com 4 fatias)
class PadPTZ(Gtk.DrawingArea):
    def __init__(self, central, diametro=280):
        super().__init__(content_width=diametro, content_height=diametro, halign=Gtk.Align.CENTER,
                         valign=Gtk.Align.CENTER)
        self.c = central
        self.cam = None
        self.ativo = None
        self.set_draw_func(self._desenha)
        # segurar = continua virando, soltar = para. (GestureClick desistia - "stopped" - no primeiro tremido do
        # dedo e mandava STOP; o arrasto segue o dedo ate ele sair da tela, e deslizar troca a direcao)
        g = Gtk.GestureDrag()
        g.connect("drag-begin", lambda _g, x, y: self._aperta(None, 1, x, y))
        g.connect("drag-update", self._arrasta)
        g.connect("drag-end", lambda *_: self._solta())
        g.connect("cancel", lambda *_: self._solta())
        self.add_controller(g)
        self._ini = (0, 0)
        self._repete = None

    def tamanho(self, d):
        self.set_content_width(d)
        self.set_content_height(d)

    def _fatia(self, x, y):
        W, H = self.get_width(), self.get_height()
        dx, dy = x - W / 2, y - H / 2
        r = math.hypot(dx, dy)
        R = min(W, H) / 2
        if r > R:
            return None
        if r < R * 0.32:
            return "STOP"
        a = math.degrees(math.atan2(dy, dx)) % 360
        return ("MOVE_RIGHT" if a < 45 or a >= 315 else "MOVE_DOWN" if a < 135 else
                "MOVE_LEFT" if a < 225 else "MOVE_UP")

    def _aperta(self, _g, _n, x, y):
        self._ini = (x, y)
        cmd = self._fatia(x, y)
        if not cmd or not self.cam:
            return
        self.ativo = cmd
        PTZ.manda(self.cam, cmd)
        self.queue_draw()
        if self._repete is None and cmd != "STOP":
            # enquanto segura, repete o comando (camera que anda so um passo por comando continua andando)
            self._repete = GLib.timeout_add(450, self._de_novo)

    def _de_novo(self):
        if self.ativo and self.ativo != "STOP" and self.cam:
            PTZ.manda(self.cam, self.ativo)
            return True
        self._repete = None
        return False

    def _arrasta(self, _g, dx, dy):
        cmd = self._fatia(self._ini[0] + dx, self._ini[1] + dy)
        if cmd and cmd != "STOP" and cmd != self.ativo and self.cam:  # deslizou para outra fatia: troca a direcao
            self.ativo = cmd
            PTZ.manda(self.cam, cmd)
            self.queue_draw()
            if self._repete is None:
                self._repete = GLib.timeout_add(450, self._de_novo)

    def _solta(self):
        if self._repete is not None:
            GLib.source_remove(self._repete)
            self._repete = None
        if self.ativo and self.cam:
            PTZ.manda(self.cam, "STOP")
        self.ativo = None
        self.queue_draw()

    def _desenha(self, _a, cr, W, H):
        R = min(W, H) / 2 - 2
        cx, cy = W / 2, H / 2
        cr.set_source_rgba(1, 1, 1, 0.07)
        cr.arc(cx, cy, R, 0, 2 * math.pi)
        cr.fill()
        if self.ativo and self.ativo != "STOP":
            ini = {"MOVE_RIGHT": -45, "MOVE_DOWN": 45, "MOVE_LEFT": 135, "MOVE_UP": 225}[self.ativo]
            cr.set_source_rgba(0.42, 0.8, 1, 0.35)
            cr.move_to(cx, cy)
            cr.arc(cx, cy, R, math.radians(ini), math.radians(ini + 90))
            cr.close_path()
            cr.fill()
        cr.set_source_rgba(1, 1, 1, 0.14)
        cr.set_line_width(2)
        for a in (45, 135, 225, 315):
            cr.move_to(cx + R * 0.32 * math.cos(math.radians(a)), cy + R * 0.32 * math.sin(math.radians(a)))
            cr.line_to(cx + R * math.cos(math.radians(a)), cy + R * math.sin(math.radians(a)))
        cr.stroke()
        cr.set_source_rgba(1, 1, 1, 0.12 if self.ativo != "STOP" else 0.3)
        cr.arc(cx, cy, R * 0.3, 0, 2 * math.pi)
        cr.fill()
        cr.set_source_rgb(1, 1, 1)
        s = R * 0.16  # setas
        for ang in (0, 90, 180, 270):
            a = math.radians(ang)
            px, py = cx + R * 0.68 * math.cos(a), cy + R * 0.68 * math.sin(a)
            cr.save()
            cr.translate(px, py)
            cr.rotate(a)
            cr.move_to(-s * 0.5, -s)
            cr.line_to(s * 0.5, 0)
            cr.line_to(-s * 0.5, s)
            cr.set_line_width(4)
            cr.stroke()
            cr.restore()
        cr.rectangle(cx - s * 0.45, cy - s * 0.45, s * 0.9, s * 0.9)
        cr.fill()


# ---------------------------------------------------------------- lista paginada (sem rolagem)
class Paginada:
    def __init__(self, cols=2, linhas=3):
        self.cols, self.linhas = cols, linhas
        self.itens, self.pag = [], 0
        self.raiz = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, vexpand=True)
        self.grade = Gtk.Grid(row_spacing=10, column_spacing=10, row_homogeneous=True, column_homogeneous=True,
                              vexpand=True)
        self.raiz.append(self.grade)
        rodinha(self.grade, lambda d: self.vai(self.pag + d))  # bolinha do mouse troca de pagina
        nav = Gtk.Box(spacing=10, halign=Gtk.Align.CENTER)
        nav.append(bt("chevron_left", lambda: self.vai(self.pag - 1), "pequeno"))
        self.rot = Gtk.Label()
        self.rot.add_css_class("cam-sub")
        nav.append(self.rot)
        nav.append(bt("chevron_right", lambda: self.vai(self.pag + 1), "pequeno"))
        self.raiz.append(nav)
        self.vazio = Gtk.Label(label="Nada por aqui.", vexpand=True)
        self.vazio.add_css_class("cam-sub")

    def forma(self, cols, linhas):
        self.cols, self.linhas = cols, linhas
        self.vai(0)

    def mostra(self, itens, cria):
        self.itens, self.cria = itens, cria
        self.vai(0)

    def vai(self, p):
        por = self.cols * self.linhas
        n = max(1, (len(self.itens) + por - 1) // por)
        self.pag = max(0, min(p, n - 1))
        limpa(self.grade)
        if not self.itens:
            self.grade.attach(self.vazio, 0, 0, 1, 1)
        for k, it in enumerate(self.itens[self.pag * por:(self.pag + 1) * por]):
            r, c = divmod(k, self.cols)
            self.grade.attach(self.cria(it), c, r, 1, 1)
        for k in range(len(self.itens[self.pag * por:(self.pag + 1) * por]), por):  # celulas vazias seguram o tamanho
            r, c = divmod(k, self.cols)
            self.grade.attach(Gtk.Box(), c, r, 1, 1)
        self.rot.set_text(f"{self.pag + 1} / {n}")


# ---------------------------------------------------------------- a pagina do app
VISTAS = [("aovivo", "videocam", "Ao vivo"), ("historico", "history", "Histórico"),
          ("revisao", "filter_none", "Revisão"), ("explorar", "search", "Explorar"),
          ("exportar", "download", "Exportar")]


class PaginaCameras:
    def __init__(self, central):
        self.c = central
        self.cam = None
        self.modo = "cheia"
        self.vista = "aovivo"
        self._v = None
        self.dia = 0  # historico: 0 = hoje
        tema.provedor(CSS, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 2)
        self.raiz = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, hexpand=True, vexpand=True)
        self.raiz.add_css_class("cam-pagina")
        self.raiz.connect("map", lambda *_: self._aparece())
        self.raiz.connect("unmap", lambda *_: self._some())

        # topo: titulo, abas das cameras e "No inicio"
        self.topo = Gtk.Box(spacing=14, margin_start=22, margin_end=22, margin_top=22)
        ic = Gtk.Label(label="photo_camera")
        ic.add_css_class("icone")
        self.topo.append(ic)
        tx = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, hexpand=True)
        t = Gtk.Label(label="Câmeras", xalign=0)
        t.add_css_class("cam-titulo")
        self.status = Gtk.Label(xalign=0)
        self.status.add_css_class("cam-sub")
        tx.append(t)
        tx.append(self.status)
        self.topo.append(tx)
        self.raiz.append(self.topo)
        linha = Gtk.Box(spacing=10, margin_start=22, margin_end=22)
        self.abas = Gtk.Box(spacing=10, hexpand=True)
        linha.append(self.abas)
        self.bt_inicio = pil("☆ No início", self._alterna_inicio)
        linha.append(self.bt_inicio)
        # numa metade da tela dividida: X volta para o relogio (igual o app Sistema aberto pelo card)
        self.bt_volta = bt("close", self._volta_relogio, "pequeno")
        self.bt_volta.set_visible(False)
        linha.append(self.bt_volta)
        self.raiz.append(linha)

        self.pilha = Gtk.Stack(vexpand=True, transition_type=Gtk.StackTransitionType.CROSSFADE, transition_duration=150,
                               margin_start=22, margin_end=22)
        self.raiz.append(self.pilha)
        self._monta_aovivo()
        self._monta_listas()
        self._monta_historico()
        self._monta_tocar()
        if tema._tela[0] > tema._tela[1]:
            GLib.idle_add(lambda: (self.set_modo(self.modo), False)[1])  # deitada: ja nasce em colunas

        self.nav = Gtk.Box(homogeneous=True, margin_start=22, margin_end=22, margin_bottom=16)
        self.nav.add_css_class("cam-nav")
        self.bts_nav = {}
        for ident, icone, rot in VISTAS:
            b = Gtk.Button()
            cx = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            i = Gtk.Label(label=icone)
            i.add_css_class("icone")
            r = Gtk.Label(label=rot)
            r.add_css_class("rot")
            cx.append(i)
            cx.append(r)
            b.set_child(cx)
            b.connect("clicked", lambda _b, v=ident: self.mostra(v))
            self.nav.append(b)
            self.bts_nav[ident] = b
        self.raiz.append(self.nav)
        Cameras.ouvir(self._cameras_chegaram)
        self._cameras_chegaram()

    # ------------------------------------------------ cameras / abas
    def _cameras_chegaram(self):
        limpa(self.abas)
        self._abas = {}
        for n in Cameras.nomes:
            b = pil(n, lambda n=n: self.escolhe(n))
            self.abas.append(b)
            self._abas[n] = b
        self.status.set_text(f"Frigate {Cameras.versao} · {len(Cameras.nomes)} câmera(s)" if Cameras.nomes
                             else "Conectando ao Frigate…")
        if Cameras.nomes and self.cam not in Cameras.nomes:
            self.escolhe(Cameras.nomes[0])

    def escolhe(self, cam):
        self.cam = cam
        for n, b in getattr(self, "_abas", {}).items():
            (b.add_css_class if n == cam else b.remove_css_class)("ativo")
        self.pad.cam = cam
        tem_ptz = bool(Cameras.ptz.get(cam))
        self.pad.set_visible(tem_ptz)
        self.sem_ptz.set_visible(not tem_ptz)
        self._marca_inicio()
        if self.vista == "aovivo" and self.raiz.get_mapped():
            self._liga_video()
        elif self.vista in ("revisao", "explorar", "exportar", "historico"):
            self.mostra(self.vista)

    def _marca_inicio(self):
        no = self.cam in prefs().get("inicio", [])
        self.bt_inicio.set_label(("★ No início" if no else "☆ No início"))
        (self.bt_inicio.add_css_class if no else self.bt_inicio.remove_css_class)("ativo")

    def _alterna_inicio(self):
        p = prefs()
        ini = p.setdefault("inicio", [])
        if self.cam in ini:
            ini.remove(self.cam)
        elif self.cam:
            ini.append(self.cam)
            p["card_oculto"] = False
        salva_prefs(p)
        self._marca_inicio()
        self.c.cameras_mudaram()

    def _volta_relogio(self):
        if getattr(self.c, "dividido", False) and getattr(self.c, "_livre", None):
            self.c._fecha_pagina_metade()

    # ------------------------------------------------ modo (tela cheia | metade da tela dividida)
    def set_modo(self, modo):
        self.modo = modo
        div = modo == "dividida"
        self.topo.set_visible(not div)
        self.bt_volta.set_visible(div)
        self.nav.set_margin_bottom(10 if div else 16)
        if tema._tela[0] > tema._tela[1]:  # deitada: tela cheia = colunas video | PTZ; a metade e em pe (alta)
            self.av.set_orientation(Gtk.Orientation.VERTICAL if div else Gtk.Orientation.HORIZONTAL)
            self.pad.tamanho(170 if div else 250)  # metade: video + PTZ + abas cabem nos 720 de altura
            # o video estica na largura toda (a altura vem dela): na metade, largura limitada e centralizado
            # (a foto/video pede a largura natural dele, 1280: so margem limita de verdade)
            self.quadro_video.set_margin_start(70 if div else 0)
            self.quadro_video.set_margin_end(70 if div else 0)
            self.area_video.set_size_request(-1, 230 if div else 400)
            self.lista.forma(2 if div else 4, 3 if div else 2)
            return
        # ao vivo: em pe, video em cima e PTZ embaixo; na metade, colunas video | PTZ
        self.av.set_orientation(Gtk.Orientation.HORIZONTAL if div else Gtk.Orientation.VERTICAL)
        self.pad.tamanho(210 if div else 280)
        self.area_video.set_size_request(-1, 236 if div else 380)
        self.lista.forma(3 if div else 2, 1 if div else 3)

    # ------------------------------------------------ ao vivo
    def _monta_aovivo(self):
        self.av = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        esq = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, hexpand=True, valign=Gtk.Align.CENTER)
        quadro = Gtk.AspectFrame(ratio=16 / 9, obey_child=False, hexpand=True)
        self.quadro_video = quadro
        ov = Gtk.Overlay()
        self.area_video = ov
        ov.set_size_request(-1, 380)  # altura fixa: o layout nao pula quando o video (re)comeca
        # embaixo: a foto atual da camera; o video so aparece por cima quando ja esta tocando de verdade
        # (os primeiros quadros do RTSP vem quebrados/verdes ate chegar um quadro-chave)
        self.foto_espera = Foto(periodo=3.0, altura=720)
        self.foto_espera.set_content_fit(Gtk.ContentFit.CONTAIN)
        self.foto_espera.add_css_class("cam-video")
        ov.set_child(self.foto_espera)
        self.video = Gtk.Picture(can_shrink=True, content_fit=Gtk.ContentFit.CONTAIN)
        self.video.add_css_class("cam-video")
        self.video.set_opacity(0)
        ov.add_overlay(self.video)
        ov.add_overlay(selo_ao_vivo())
        dois = Gtk.GestureClick(n_points=1)
        dois.connect("pressed", lambda _g, n, *_: self.tela_cheia() if n == 2 else None)
        ov.add_controller(dois)
        quadro.set_child(ov)
        esq.append(quadro)
        ctl = Gtk.Box(spacing=10)
        self.bt_som = bt("volume_off", self._alterna_som, "pequeno")
        ctl.append(self.bt_som)
        ctl.append(bt("picture_in_picture_alt", lambda: self.c.cam_pip(self.cam), "pequeno"))
        ctl.append(bt("fullscreen", self.tela_cheia, "pequeno"))
        ctl.append(Gtk.Box(hexpand=True))
        ctl.append(pil("Abrir no Frigate", lambda: self.c.abre_link(BASE)))
        esq.append(ctl)
        self.av.append(esq)
        dir_ = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER, halign=Gtk.Align.CENTER,
                       vexpand=True)
        self.pad = PadPTZ(self.c)
        dir_.append(self.pad)
        self.sem_ptz = Gtk.Label(label="Esta câmera não se move")
        self.sem_ptz.add_css_class("cam-sub")
        dir_.append(self.sem_ptz)
        self.av.append(dir_)
        self.pilha.add_named(self.av, "aovivo")

    def _liga_video(self):
        self._desliga_video()
        if not self.cam:
            return
        if self.foto_espera.cam != self.cam:
            self.foto_espera.troca(self.cam)
        self._v = Video.de(self.cam)  # o mesmo video do card/Casa/PiP: se ja estava aberto, aparece na hora
        self._v.set_mudo(getattr(self, "_mudo", True))
        self._v.usa(self, self._mostra_video)

    def _mostra_video(self, paintable):
        self.video.set_paintable(paintable)
        self.video.set_opacity(1 if paintable else 0)

    def _desliga_video(self):
        v = getattr(self, "_v", None)
        if v:
            v.set_mudo(True)  # som so dentro do app
            v.solta(self)
            self._v = None
        self.video.set_opacity(0)
        self.video.set_paintable(None)

    def _alterna_som(self):
        self._mudo = not getattr(self, "_mudo", True)
        if getattr(self, "_v", None):
            self._v.set_mudo(self._mudo)
        self.bt_som.get_child().set_text("volume_off" if self._mudo else "volume_up")

    def tela_cheia(self):
        if self.cam:
            self.c.cam_tela_cheia(self.cam)

    def _aparece(self):
        if self.vista == "aovivo":
            self._liga_video()

    def _some(self):
        self._desliga_video()
        self._para_tocar()

    # ------------------------------------------------ revisao / explorar / exportar (lista paginada)
    def _monta_listas(self):
        cx = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.lista_topo = Gtk.Box(spacing=10)
        self.lista_tit = Gtk.Label(xalign=0, hexpand=True)
        self.lista_tit.add_css_class("cam-sub")
        self.lista_topo.append(self.lista_tit)
        self.bt_exportar = pil("Exportar últimos 5 min", self._exporta, "ativo")
        self.lista_topo.append(self.bt_exportar)
        cx.append(self.lista_topo)
        self.lista = Paginada()
        cx.append(self.lista.raiz)
        self.pilha.add_named(cx, "lista")

    def _cartao(self, foto_url, tit, sub, ao_tocar):
        b = Gtk.Button()
        b.add_css_class("cam-item")
        caixa = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        q = Gtk.AspectFrame(ratio=16 / 9, obey_child=False)
        p = Gtk.Picture(can_shrink=True, content_fit=Gtk.ContentFit.COVER)
        p.add_css_class("cam-foto")
        q.set_child(p)
        caixa.append(q)
        if foto_url:
            baixa_textura(foto_url, lambda t: t and p.set_paintable(t))
        a = Gtk.Label(label=tit, xalign=0, ellipsize=Pango.EllipsizeMode.END)
        a.add_css_class("cam-item-tit")
        s = Gtk.Label(label=sub, xalign=0, ellipsize=Pango.EllipsizeMode.END)
        s.add_css_class("cam-item-sub")
        caixa.append(a)
        caixa.append(s)
        b.set_child(caixa)
        b.connect("clicked", lambda *_: ao_tocar())
        return b

    def _carrega_lista(self, vista):
        cam = self.cam
        self.lista_tit.set_text("Carregando…")
        self.bt_exportar.set_visible(vista == "exportar")
        if vista == "revisao":
            def f():
                return api(f"/api/review?limit=60&cameras={cam}") or []

            def cria(r):
                det = (r.get("data") or {}).get("detections") or []
                objs = ", ".join((r.get("data") or {}).get("objects") or []) or r.get("severity", "")
                foto = url(f"/api/events/{det[0]}/thumbnail.jpg") if det else url(f"/api/{cam}/latest.jpg?h=180")
                fim = r.get("end_time") or time.time()
                return self._cartao(foto, objs.capitalize() or "Movimento", hora(r["start_time"]),
                                    lambda: self.toca(url(f"/vod/{cam}/start/{int(r['start_time']) - 2}/end/{int(fim) + 2}/index.m3u8"),
                                                      f"Revisão · {objs} às {hora(r['start_time'])}"))
            tit = "Revisão: alertas e detecções"
        elif vista == "explorar":
            def f():
                return api(f"/api/events?limit=60&cameras={cam}&include_thumbnails=0") or []

            def cria(e):
                rot = (e.get("sub_label") or e.get("label") or "objeto")
                rot = rot if isinstance(rot, str) else str(rot[0])
                return self._cartao(url(f"/api/events/{e['id']}/thumbnail.jpg"), rot.capitalize(),
                                    hora(e["start_time"]) + (f" · {int((e.get('top_score') or 0) * 100)}%" if e.get("top_score") else ""),
                                    lambda: self.toca(url(f"/api/events/{e['id']}/clip.mp4"), f"{rot} às {hora(e['start_time'])}"))
            tit = "Explorar: objetos detectados"
        else:
            def f():
                return [x for x in (api("/api/exports") or []) if not x.get("in_progress")]

            def cria(x):
                caminho = (x.get("video_path") or "").replace("/media/frigate", "")
                return self._cartao(url(f"/api/{x['camera']}/latest.jpg?h=180"), x.get("name") or x["id"],
                                    f"{x['camera']} · {hora(x.get('date') or 0)}",
                                    lambda: self.toca(url(caminho), x.get("name") or "Exportação"))
            tit = "Exportações"

        def pronto(itens):
            if self.vista != vista or self.cam != cam:
                return
            self.lista_tit.set_text(f"{tit} · {len(itens)}")
            self.lista.mostra(itens, cria)
        em_thread(f, pronto)

    def _exporta(self):
        cam, fim = self.cam, int(time.time())
        nome = f"{cam} {time.strftime('%d/%m %H:%M')} (5 min)"
        self.lista_tit.set_text("Exportando… (o Frigate leva alguns segundos)")
        em_thread(lambda: post(f"/api/export/{cam}/start/{fim - 300}/end/{fim}", {"playback": "realtime", "name": nome}),
                  lambda _r: GLib.timeout_add(4000, lambda: (self.vista == "exportar" and self._carrega_lista("exportar"), False)[1]))

    # ------------------------------------------------ historico: dias e horas com gravacao
    def _monta_historico(self):
        cx = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.dias = Gtk.Box(spacing=8)
        cx.append(self.dias)
        self.horas = Gtk.Grid(row_spacing=8, column_spacing=8, row_homogeneous=True, column_homogeneous=True,
                              vexpand=True)
        cx.append(self.horas)
        dica = Gtk.Label(label="Toque numa hora para assistir a gravação (mais azul = mais movimento)", xalign=0, wrap=True)
        dica.add_css_class("cam-sub")
        cx.append(dica)
        self.pilha.add_named(cx, "historico")

    def _carrega_historico(self):
        cam = self.cam
        limpa(self.dias)
        hoje = time.time()
        for d in range(5):
            t = time.localtime(hoje - d * 86400)
            rot = "Hoje" if d == 0 else ("Ontem" if d == 1 else time.strftime("%d/%m", t))
            b = pil(rot, lambda d=d: (setattr(self, "dia", d), self._carrega_historico()))
            if d == self.dia:
                b.add_css_class("ativo")
            self.dias.append(b)
        limpa(self.horas)
        alvo = time.strftime("%Y-%m-%d", time.localtime(hoje - self.dia * 86400))

        def pronto(res):
            if self.vista != "historico" or self.cam != cam:
                return
            dia = next((x for x in (res or []) if x.get("day") == alvo), {})
            horas = {int(h["hour"]): h for h in dia.get("hours", [])}
            maxmov = max([h.get("motion", 0) for h in horas.values()] or [1]) or 1
            cols = 6 if self.modo == "cheia" else 8
            for h in range(24):
                b = Gtk.Button(label=f"{h:02d}h")
                b.add_css_class("cam-hora")
                info = horas.get(h)
                if info:
                    b.add_css_class("tem")
                    if info.get("motion", 0) > maxmov * 0.4:
                        b.add_css_class("muito")
                    ini = int(time.mktime(time.strptime(f"{alvo} {h:02d}", "%Y-%m-%d %H")))
                    b.connect("clicked", lambda _b, ini=ini, h=h: self.toca(
                        url(f"/vod/{cam}/start/{ini}/end/{ini + 3600}/index.m3u8"), f"{Cameras.nome(cam)} · {alvo[8:]}/{alvo[5:7]} {h:02d}h"))
                else:
                    b.set_sensitive(False)
                r, c = divmod(h, cols)
                self.horas.attach(b, c, r, 1, 1)
        em_thread(lambda: api(f"/api/{cam}/recordings/summary?timezone={FUSO}"), pronto)

    # ------------------------------------------------ tocar um clipe / gravacao
    def _monta_tocar(self):
        cx = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        topo = Gtk.Box(spacing=10)
        topo.append(bt("arrow_back", lambda: self.mostra(self._volta), "pequeno"))
        self.toc_tit = Gtk.Label(xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END)
        self.toc_tit.add_css_class("cam-item-tit")
        topo.append(self.toc_tit)
        cx.append(topo)
        self.player = Gtk.Video(autoplay=True, vexpand=True)
        self.player.add_css_class("cam-video")
        cx.append(self.player)
        self.pilha.add_named(cx, "tocar")
        self._volta = "revisao"

    def toca(self, u, titulo):
        self._volta = self.vista
        self.toc_tit.set_text(titulo)
        self.player.set_file(Gio.File.new_for_uri(u))
        self.vista = "tocar"
        self.pilha.set_visible_child_name("tocar")

    def _para_tocar(self):
        self.player.set_file(None)

    # ------------------------------------------------ navegacao entre as vistas
    def mostra(self, vista):
        if vista != "tocar":
            self._para_tocar()
        self.vista = vista
        for v, b in self.bts_nav.items():
            (b.add_css_class if v == vista else b.remove_css_class)("ativo")
        if vista == "aovivo":
            self.pilha.set_visible_child_name("aovivo")
            if self.raiz.get_mapped():
                self._liga_video()
            return
        self._desliga_video()
        if vista == "historico":
            self.pilha.set_visible_child_name("historico")
            self._carrega_historico()
        else:
            self.pilha.set_visible_child_name("lista")
            self._carrega_lista(vista)


# ---------------------------------------------------------------- card do inicio (abaixo do player)
class CardCameras:
    """Foto ao vivo (atualizada) das cameras marcadas "No inicio"; deslizar troca; olho oculta; toque abre."""

    def __init__(self, central):
        self.c = central
        self.i = 0
        self.raiz = Gtk.Box(spacing=14)
        self.raiz.add_css_class("tocando-cartao")
        self.raiz.add_css_class("cam-card")
        q = Gtk.AspectFrame(ratio=16 / 9, obey_child=False)
        q.set_size_request(240, 135)
        ov = Gtk.Overlay()
        self.video = AoVivo(fixo=(240, 135))  # video ao vivo de verdade (antes: foto a cada 2 s, o tempo "saltava")
        ov.set_child(self.video)
        ov.add_overlay(selo_ao_vivo())
        q.set_child(ov)
        self.raiz.append(q)
        info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, valign=Gtk.Align.CENTER, hexpand=True)
        self.nome = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END)
        self.nome.add_css_class("tocando-faixa")
        sub = Gtk.Label(label="Frigate · toque para abrir", xalign=0)
        sub.add_css_class("tocando-artista")
        self.dots = Gtk.Box(spacing=6, margin_top=10)
        for w in (self.nome, sub, self.dots):
            info.append(w)
        self.raiz.append(info)
        bts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, valign=Gtk.Align.CENTER)
        bts.append(bt("fullscreen", lambda: self.c.abrir_camera(self.atual()), "pequeno"))
        bts.append(bt("visibility_off", self.oculta, "pequeno"))
        self.raiz.append(bts)
        # tocar (foto ou nome) abre a camera; deslizar / bolinha do mouse troca de camera
        gesto_cartao(q, lambda: self.c.abrir_camera(self.atual()), self.passa)
        gesto_cartao(info, lambda: self.c.abrir_camera(self.atual()), self.passa)
        self.atualiza()

    def lista(self):
        p = prefs()
        return [c for c in p.get("inicio", []) if not Cameras.nomes or c in Cameras.nomes]

    def atual(self):
        l = self.lista()
        return l[self.i % len(l)] if l else None

    def passa(self, d):
        if getattr(self.c, "card_passa", None) and self.c.card_passa(self, d):
            return  # passou da ultima camera: card do Servidor
        l = self.lista()
        if l:
            self.i = (self.i + d) % len(l)
            self.atualiza()

    def oculta(self):
        p = prefs()
        p["card_oculto"] = True
        salva_prefs(p)
        self.atualiza()

    def atualiza(self):
        l = self.lista()
        vis = bool(l) and not prefs().get("card_oculto")
        self.raiz.set_visible(vis)
        if not vis:
            return
        cam = self.atual()
        self.nome.set_text(Cameras.nome(cam))
        self.video.troca(cam)
        limpa(self.dots)
        for k in range(len(l)):
            d = Gtk.Box()
            d.add_css_class("cam-dot")
            if k == self.i % len(l):
                d.add_css_class("ativo")
            self.dots.append(d)
        if hasattr(self.c, "card_servidor") and self.c.servidor_no_inicio():  # mais um ponto: o card do Servidor
            d = Gtk.Box()
            d.add_css_class("cam-dot")
            self.dots.append(d)


# ---------------------------------------------------------------- carrossel do relogio (player / cameras)
class Carrossel:
    """Na metade do Relogio: o player e, deslizando, as cameras marcadas "No inicio"."""

    def __init__(self, central, player_raiz):
        self.c = central
        self.raiz = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, hexpand=True)
        self.pilha = Gtk.Stack(transition_type=Gtk.StackTransitionType.SLIDE_LEFT_RIGHT, transition_duration=220,
                               vexpand=True)
        self.pilha.add_named(player_raiz, "player")
        self.raiz.append(self.pilha)
        self.dots = Gtk.Box(spacing=6, halign=Gtk.Align.CENTER)
        self.raiz.append(self.dots)
        # deslizar / bolinha do mouse: player <-> cameras; tocar numa camera abre (no player, os botoes dele)
        gesto_cartao(self.pilha, self._tocou, self.passa)
        # rolagem automatica: troca a cada 8 s; qualquer toque / rodinha no card pausa 20 s
        self.auto, self._pausa_ate = False, 0
        olha = Gtk.EventControllerLegacy()  # so observa (nunca rouba o toque dos botoes / da barra)
        olha.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        def ve(c, ev):
            ev = ev or c.get_current_event()  # o PyGObject as vezes entrega o evento como None
            if ev is not None and ev.get_event_type() in (Gdk.EventType.BUTTON_PRESS, Gdk.EventType.TOUCH_BEGIN,
                                                          Gdk.EventType.SCROLL):
                self._mexeu()
            return False
        olha.connect("event", ve)
        self.raiz.add_controller(olha)
        GLib.timeout_add_seconds(8, self._gira)
        self.cams = []
        self.atualiza()

    def _mexeu(self, *_a):
        self._pausa_ate = time.time() + 20
        return False

    def _gira(self):
        if self.auto and self.raiz.get_mapped() and time.time() >= self._pausa_ate and len(self._nomes()) > 1:
            self.passa(1)
        return True

    def atualiza(self):
        cams = [c for c in prefs().get("inicio", []) if not Cameras.nomes or c in Cameras.nomes]
        if cams != self.cams:
            for n in self.cams:
                w = self.pilha.get_child_by_name("cam:" + n)
                if w:
                    self.pilha.remove(w)
            self.cams = cams
            for n in cams:
                cx = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, valign=Gtk.Align.CENTER)
                q = Gtk.AspectFrame(ratio=16 / 9, obey_child=False)
                q.set_size_request(300, 169)
                ov = Gtk.Overlay()
                ov.set_child(AoVivo(n, fixo=(300, 169)))  # so a pagina visivel do carrossel toca
                ov.add_overlay(selo_ao_vivo())
                q.set_child(ov)
                cx.append(q)
                t = Gtk.Label(label=Cameras.nome(n))
                t.add_css_class("tocando-faixa")
                s = Gtk.Label(label="Frigate · toque para abrir")
                s.add_css_class("tocando-artista")
                cx.append(t)
                cx.append(s)
                self.pilha.add_named(cx, "cam:" + n)
        # card do Servidor (app Sistema), depois das cameras - se estiver "No inicio"
        if getattr(self, "serv", None) is None and getattr(self.c, "sistema", None) is not None:
            import sistema_ui
            self.serv = sistema_ui.CardServidor(self.c, self.c.sistema, carrossel=True)
            self.serv.raiz.set_valign(Gtk.Align.CENTER)
            self.c.card_servidor_rel = self.serv
            self.pilha.add_named(self.serv.raiz, "servidor")
            self.serv.atualiza()
        if self.pilha.get_visible_child_name() not in self._nomes():
            self.pilha.set_visible_child_name("player")
        self._pontos()

    def _nomes(self):
        serv = ["servidor"] if getattr(self, "serv", None) is not None and self.c.servidor_no_inicio() else []
        return ["player"] + ["cam:" + n for n in self.cams] + serv

    def _tocou(self):
        atual = self.pilha.get_visible_child_name() or ""
        if atual.startswith("cam:"):
            self.c.abrir_camera(atual[4:])
        elif atual == "servidor":
            self.c.abrir_aqui("sistema")  # na metade do relogio, nao em tela cheia

    def passa(self, d):
        nomes = self._nomes()
        if len(nomes) < 2:
            return
        k = nomes.index(self.pilha.get_visible_child_name() or "player")
        self.pilha.set_transition_type(Gtk.StackTransitionType.SLIDE_LEFT if d > 0 else Gtk.StackTransitionType.SLIDE_RIGHT)
        self.pilha.set_visible_child_name(nomes[(k + d) % len(nomes)])
        self._pontos()

    def _pontos(self):
        limpa(self.dots)
        nomes = self._nomes()
        self.dots.set_visible(len(nomes) > 1)
        atual = self.pilha.get_visible_child_name() or "player"
        for n in nomes:
            d = Gtk.Box()
            d.add_css_class("cam-dot")
            if n == atual:
                d.add_css_class("ativo")
            self.dots.append(d)
