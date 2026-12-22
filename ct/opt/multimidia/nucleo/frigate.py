"""Frigate: lista de cameras, enderecos de video, preferencias e movimento (PTZ por MQTT)."""
import json
import os
import queue
import threading
import time
import urllib.request

from gi.repository import GLib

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
BASE = (_E.get("FRIGATE_URL") or "http://127.0.0.1:5000").rstrip("/")
RTSP = (_E.get("FRIGATE_RTSP") or "rtsp://127.0.0.1:8554").rstrip("/")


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

    aquece = None  # a interface poe aqui a funcao que guarda a foto recente de cada camera

    @classmethod
    def _aquece(cls):
        if cls.aquece:
            cls.aquece(cls.nomes)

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
