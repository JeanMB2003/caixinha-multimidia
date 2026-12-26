#!/usr/bin/env python3
"""
Caixinha Bluetooth - controle de saida de audio e Bluetooth pelo Home Assistant
e pela central multimidia (tela do CT).

Publica via MQTT Discovery o dispositivo "Caixinha Bluetooth" no Home Assistant:
  - select  "Saida de audio"          -> alto-falante local (USB) ou Bluetooth
  - number  "Volume"
  - text    "Tocar musica"             -> a automacao do HA manda o Music Assistant tocar
  - button  "Procurar dispositivos"    -> busca aparelhos Bluetooth por ~15 s
  - select  "Parear / conectar"
  - button  "Desconectar Bluetooth"
  - select  "Esquecer dispositivo"
  - sensor  "Bluetooth"                -> aparelho conectado (ou "Desconectado")
  - switch  "Visivel para parear"      -> celular encontra a caixinha por 3 min
  - text    "PIN do Moonlight"         -> digite o PIN que o Moonlight mostra ao parear (vai para o Sunshine)
  - sensor  "Pareamento Moonlight"     -> pedido pendente / resultado do ultimo PIN
  - switch  "Saida do MPD"             -> liga/desliga o som do MPD (Music Assistant)

A central multimidia (multimidia.py) usa a mesma logica pela API local
http://127.0.0.1:8095 (GET /estado, POST /comando {"comando": ..., "valor": ...}, GET e POST /links).

Pareamento: este servico registra um agente no bluez (DisplayYesNo). Quando um
aparelho pede confirmacao, o PIN vai para o HA e para a tela; quem responder
primeiro (HA ou tela) decide. Sem resposta em 45 s o pareamento e recusado.
"""

import json
import os
import re
import select
import socket
import subprocess
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import paho.mqtt.client as mqtt

import monitor_som
import telinha

# ---------------------------------------------------------------- configuracao
def load_env(path):
    env = {}
    if os.path.exists(path):
        for line in open(path, encoding="utf8"):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    return env

AMB = load_env("/etc/caixinha/ambiente")
os.environ.update(AMB)
CFG = load_env("/etc/caixinha/mqtt.env")
MQTT_HOST = CFG.get("MQTT_HOST", "")  # vazio: ainda nao configurado no app Conexoes
MQTT_PORT = int(CFG.get("MQTT_PORT") or "1883")
MQTT_USER = CFG.get("MQTT_USER")
MQTT_PASS = CFG.get("MQTT_PASS")

# ---------------------------------------------------------------- identidade (uma por caixinha)
# /var/lib/multimidia/identidade.json: {"id", "nome", "node", "mac"}. O id/node mudam se o MAC do eth0 mudar
# (container clonado / restaurado em outra maquina): duas caixinhas nunca dividem o mesmo dispositivo no HA.
# A caixinha que ja existia antes disso (com MQTT configurado) fica com o node antigo "caixinha_bt": o HA,
# os scripts e as automacoes dela continuam iguais.
IDENT = "/var/lib/multimidia/identidade.json"


def _mac():
    try:
        return open("/sys/class/net/eth0/address").read().strip()
    except OSError:
        return ""


def _carrega_identidade():
    import uuid
    try:
        d = json.load(open(IDENT, encoding="utf8"))
    except (OSError, ValueError):
        d = {}
    mac, mudou = _mac(), False
    if not d.get("id"):
        d = {"id": uuid.uuid4().hex[:8], "nome": "Caixinha", "mac": mac,
             "node": "caixinha_bt" if MQTT_HOST else None}
        mudou = True
    elif mac and d.get("mac") != mac:  # clone: identidade nova (o nome fica)
        d.update(id=uuid.uuid4().hex[:8], mac=mac, node=None)
        mudou = True
    if not d.get("node"):
        d["node"] = f"caixinha_{d['id']}"
        mudou = True
    if mudou:
        try:
            with open(IDENT + ".tmp", "w", encoding="utf8") as f:
                json.dump(d, f, ensure_ascii=False)
            os.replace(IDENT + ".tmp", IDENT)
        except OSError as e:
            print(f"[identidade] {e}", flush=True)
    return d


IDENTIDADE = _carrega_identidade()
NODE = IDENTIDADE["node"]
LEGADO = NODE == "caixinha_bt"  # entidades com os ids de antes (caixinha_saida_de_audio...)
BASE = f"caixinha/{NODE}"
DISC = "homeassistant"
NADA = "—"
LOCAL_SINK = "caixinha_local"
NOME_BONITO = {LOCAL_SINK: "Caixas de som"}  # vale ja, sem reiniciar o som
SCAN_SECONDS = 15
REFRESH_SECONDS = 5
VISIVEL_SEGUNDOS = 180
PIN_TIMEOUT = 45
API_PORTA = 8095
SUNSHINE = "https://127.0.0.1:47990"
SUNSHINE_CREDS = "/etc/multimidia/sunshine.creds"
MPD = ("127.0.0.1", 6600)

def _versao():
    try:
        return open("/opt/multimidia/VERSAO", encoding="utf8").readline().strip()
    except OSError:
        return ""


DEVICE = {
    "identifiers": [NODE],
    "name": IDENTIDADE.get("nome") or "Caixinha",
    "manufacturer": "Caixinha",
    "model": "Caixinha multimídia",
    "sw_version": _versao(),
}

lock = threading.RLock()
state = {
    "sinks": {}, "nearby": {}, "paired": {}, "connected": None, "scanning": False,
    "visivel": False, "pin": None,          # pin: {"aparelho", "codigo", "tipo"}
    "mpd": None,
    "tocando": None,                        # {"player", "estado", "titulo", "artista"} (vem da tela)
}
capa = {"jpeg": b"", "url": None}            # capa da faixa atual, ja reduzida (JPEG ~120x120)
MIDIA_OK = ("PlayPause", "Play", "Pause", "Next", "Previous")
midia_fila = []                              # comandos de midia esperando a tela (GET /midia)
midia_cond = threading.Condition()


# ---------------------------------------------------------------- utilidades
def run(cmd, timeout=30):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except (subprocess.TimeoutExpired, FileNotFoundError) as e:
        return 124, str(e)


def btctl(*args, timeout=30):
    return run(["bluetoothctl", *args], timeout=timeout)


def parse_devices(text):
    devs = {}
    for line in text.splitlines():
        m = re.match(r"Device ([0-9A-F:]{17}) (.+)", line.strip())
        if m:
            mac, name = m.group(1), m.group(2).strip()
            if name.replace("-", ":") == mac:  # sem nome amigavel
                continue
            devs[mac] = name
    return devs


def label(mac, name):
    return f"{name} ({mac})"


def mac_from_label(text):
    m = re.search(r"\(?([0-9A-F]{2}(?::[0-9A-F]{2}){5})\)?\s*$", (text or "").upper())
    return m.group(1) if m else None


# ---------------------------------------------------------------- audio (PipeWire)
def list_sinks():
    code, out = run(["pactl", "-f", "json", "list", "sinks"])
    sinks = {}
    if code == 0:
        try:
            for s in json.loads(out):
                if s["name"].startswith("sink-sunshine"):  # saidas virtuais do Sunshine: nao sao escolhas
                    continue
                sinks[s["name"]] = NOME_BONITO.get(s["name"]) or s.get("description") or s["name"]
        except ValueError:
            pass
    return sinks


def default_sink():
    code, out = run(["pactl", "get-default-sink"])
    return out.strip() if code == 0 else None


def get_volume():
    code, out = run(["pactl", "get-sink-volume", "@DEFAULT_SINK@"])
    m = re.search(r"(\d+)%", out) if code == 0 else None
    return int(m.group(1)) if m else None


def set_volume(pct):
    pct = max(0, min(100, int(round(float(pct)))))
    run(["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{pct}%"])


ESCOLHIDA = {"v": None}  # ultima saida escolhida (HA/tela/Bluetooth)


def set_output(sink_name):
    ESCOLHIDA["v"] = sink_name
    run(["pactl", "set-default-sink", sink_name])
    _, out = run(["pactl", "list", "short", "sink-inputs"])
    for line in out.splitlines():
        sid = line.split("\t")[0]
        if sid.isdigit():
            run(["pactl", "move-sink-input", sid, sink_name])


# ---------------------------------------------------------------- MPD (saida liga/desliga)
def mpd_cmd(cmd):
    try:
        with socket.create_connection(MPD, timeout=3) as s:
            f = s.makefile("rw", encoding="utf8", newline="\n")
            f.readline()  # OK MPD x.y
            f.write(cmd + "\n"); f.flush()
            linhas = []
            while True:
                l = f.readline()
                if not l or l.startswith("OK") or l.startswith("ACK"):
                    return linhas if l.startswith("OK") else None
                linhas.append(l.rstrip("\n"))
    except OSError:
        return None


def mpd_ativo():
    out = mpd_cmd("outputs")
    if out is None:
        return None
    for l in out:
        if l.startswith("outputenabled:"):
            return l.split(":", 1)[1].strip() == "1"
    return None


def mpd_definir(ligar):
    mpd_cmd("enableoutput 0" if ligar else "disableoutput 0")


# ---------------------------------------------------------------- Moonlight (pareamento no Sunshine)
moon = {"status": "—"}


def _sunshine(metodo, caminho, dados=None):
    import base64, ssl, urllib.request
    cred = load_env(SUNSHINE_CREDS)
    aut = base64.b64encode(f"{cred.get('SUNSHINE_USUARIO', '')}:{cred.get('SUNSHINE_SENHA', '')}".encode()).decode()
    req = urllib.request.Request(SUNSHINE + caminho, method=metodo,
                                 data=json.dumps(dados).encode() if dados is not None else None,
                                 headers={"Authorization": f"Basic {aut}", "Content-Type": "application/json"})
    ctx = ssl.create_default_context()
    ctx.check_hostname, ctx.verify_mode = False, ssl.CERT_NONE  # certificado proprio do Sunshine, so local
    with urllib.request.urlopen(req, timeout=8, context=ctx) as r:
        return json.loads(r.read() or b"{}")


def moonlight_pendentes():
    try:
        return _sunshine("GET", "/api/pin").get("pairings", [])
    except Exception:
        return None


def moonlight_pin(pin):
    pin = re.sub(r"\D", "", str(pin))
    if len(pin) != 4:
        moon["status"] = "PIN inválido (são 4 números)"
        return
    pend = moonlight_pendentes()
    if pend is None:
        moon["status"] = "Sunshine indisponível"
    elif not pend:
        moon["status"] = "Nenhum pedido: inicie o pareamento no Moonlight primeiro"
    else:
        p = pend[-1]
        try:
            r = _sunshine("POST", "/api/pin", {"pin": pin, "name": f"Moonlight {p.get('address', '')}".strip(),
                                               "pairing_id": p["id"]})
            ok = bool(r.get("status"))
        except Exception:
            ok = False
        moon["status"] = f"Pareado: {p.get('address', '')}" if ok else "PIN recusado pelo Sunshine"
    print(f"[moonlight] {moon['status']}", flush=True)
    publish_state()


def texto_moonlight():
    pend = moonlight_pendentes()
    if pend:
        return f"Aguardando PIN ({pend[-1].get('address', '?')})"
    return moon["status"]


# ---------------------------------------------------------------- Bluetooth (bluetoothctl)
def refresh_bt():
    _, out_all = btctl("devices")
    _, out_paired = btctl("devices", "Paired")
    _, out_conn = btctl("devices", "Connected")
    with lock:
        state["nearby"] = parse_devices(out_all)
        state["paired"] = parse_devices(out_paired)
        conn = parse_devices(out_conn)
        state["connected"] = next(iter(conn.items()), None)


def scan():
    with lock:
        if state["scanning"]:
            return
        state["scanning"] = True
    publish_state()
    btctl("--timeout", str(SCAN_SECONDS), "scan", "on", timeout=SCAN_SECONDS + 10)
    with lock:
        state["scanning"] = False
    refresh_all()


def pair_connect(mac):
    btctl("trust", mac)
    ok, msg = agente.parear(mac) if agente.pronto else (False, "agente indisponivel")
    if not ok and "AlreadyExists" not in msg:
        print(f"[pareamento] {mac}: {msg[-200:]}", flush=True)
        # sem agente (ou falhou): tenta o caminho antigo
        code, out = btctl("pair", mac, timeout=40)
        if code != 0 and "AlreadyExists" not in out:
            print(f"[pareamento] {mac}: {out.strip()[-200:]}", flush=True)
    btctl("connect", mac, timeout=30)
    for _ in range(15):  # espera o PipeWire criar a saida Bluetooth e muda para ela
        time.sleep(1)
        bt = [n for n in list_sinks() if n.startswith("bluez_output.") and mac.replace(":", "_") in n]
        if bt:
            set_output(bt[0])
            break
    refresh_all()


def connect_only(mac):
    btctl("connect", mac, timeout=30)
    for _ in range(10):
        time.sleep(1)
        bt = [n for n in list_sinks() if n.startswith("bluez_output.") and mac.replace(":", "_") in n]
        if bt:
            set_output(bt[0])
            break
    refresh_all()


def disconnect():
    with lock:
        conn = state["connected"]
    if conn:
        btctl("disconnect", conn[0])
    set_output(LOCAL_SINK)
    refresh_all()


def forget(mac):
    btctl("remove", mac)
    set_output(LOCAL_SINK)
    refresh_all()


# ---------------------------------------------------------------- agente de pareamento (D-Bus)
class Agente:
    """Agente bluez (DisplayYesNo) num thread com loop GLib proprio."""
    CAMINHO = "/caixinha/agente"

    def __init__(self):
        self.pronto = False
        self.pendente = None      # (ok_cb, err_cb, timer_id)
        self.bus = None
        threading.Thread(target=self._loop, daemon=True).start()

    # -- loop
    def _loop(self):
        try:
            import dbus, dbus.service, dbus.mainloop.glib
            from gi.repository import GLib
        except ImportError as e:
            print(f"[agente] sem dbus/gi: {e}", flush=True)
            return
        self.dbus, self.GLib = dbus, GLib
        dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
        self.ctx = GLib.MainContext.default()
        self.bus = dbus.SystemBus()
        agente = self

        class Obj(dbus.service.Object):
            @dbus.service.method("org.bluez.Agent1", in_signature="", out_signature="")
            def Release(self):
                agente.pronto = False

            @dbus.service.method("org.bluez.Agent1", in_signature="os", out_signature="")
            def AuthorizeService(self, device, uuid):
                return

            @dbus.service.method("org.bluez.Agent1", in_signature="o", out_signature="s")
            def RequestPinCode(self, device):
                agente._mostra(device, "0000", "pin")
                return "0000"

            @dbus.service.method("org.bluez.Agent1", in_signature="o", out_signature="u")
            def RequestPasskey(self, device):
                return dbus.UInt32(0)

            @dbus.service.method("org.bluez.Agent1", in_signature="ouq", out_signature="")
            def DisplayPasskey(self, device, passkey, entered):
                agente._mostra(device, f"{int(passkey):06d}", "exibir")

            @dbus.service.method("org.bluez.Agent1", in_signature="os", out_signature="")
            def DisplayPinCode(self, device, pincode):
                agente._mostra(device, str(pincode), "exibir")

            @dbus.service.method("org.bluez.Agent1", in_signature="ou", out_signature="",
                                 async_callbacks=("ok", "err"))
            def RequestConfirmation(self, device, passkey, ok, err):
                agente._pede(device, f"{int(passkey):06d}", ok, err)

            @dbus.service.method("org.bluez.Agent1", in_signature="o", out_signature="",
                                 async_callbacks=("ok", "err"))
            def RequestAuthorization(self, device, ok, err):
                agente._pede(device, "", ok, err)

            @dbus.service.method("org.bluez.Agent1", in_signature="", out_signature="")
            def Cancel(self):
                agente._limpa(cancelado=True)

        self.obj = Obj(self.bus, self.CAMINHO)
        self.bus.watch_name_owner("org.bluez", lambda dono: dono and GLib.timeout_add_seconds(2, self._registra))
        # volume do celular (AVRCP "volume absoluto") -> volume da caixinha
        self.bus.add_signal_receiver(self._transporte_mudou, signal_name="PropertiesChanged",
                                     dbus_interface="org.freedesktop.DBus.Properties",
                                     bus_name="org.bluez", path_keyword="caminho")
        GLib.MainLoop().run()

    # ---- volume sincronizado com o celular (celular tocando NA caixinha)
    _ultimo_vol_cel = {"v": None, "t": 0.0}

    def _transporte_mudou(self, iface, mudou, _inval, caminho=None):
        if iface != "org.bluez.MediaTransport1" or "Volume" not in mudou:
            return
        if not self._e_celular_tocando(caminho):
            return
        pct = round(int(mudou["Volume"]) * 100 / 127)
        u = self._ultimo_vol_cel
        if u["v"] == pct and time.time() - u["t"] < 2:  # eco do que nos mesmos mandamos
            return
        u["v"], u["t"] = pct, time.time()
        print(f"[agente] volume do celular: {pct}%", flush=True)
        in_thread(lambda: (set_volume(pct), publish_state()))

    def _e_celular_tocando(self, caminho):
        """Transporte de um aparelho que manda audio PARA a caixinha (no CT o transporte e do perfil local A2DP Sink, UUID 110b)."""
        try:
            props = self.dbus.Interface(self.bus.get_object("org.bluez", caminho), "org.freedesktop.DBus.Properties")
            return str(props.Get("org.bluez.MediaTransport1", "UUID")).lower().startswith("0000110b")
        except Exception:
            return False

    def volume_para_celular(self, pct):
        """Volume mudado na central/HA: a barra do celular acompanha."""
        def _faz():
            try:
                om = self.dbus.Interface(self.bus.get_object("org.bluez", "/"), "org.freedesktop.DBus.ObjectManager")
                for path, ifs in om.GetManagedObjects().items():
                    t = ifs.get("org.bluez.MediaTransport1")
                    if t and str(t.get("UUID", "")).lower().startswith("0000110b") and "Volume" in t:
                        v = max(0, min(127, round(int(pct) * 127 / 100)))
                        self._ultimo_vol_cel.update(v=round(v * 100 / 127), t=time.time())
                        props = self.dbus.Interface(self.bus.get_object("org.bluez", path),
                                                    "org.freedesktop.DBus.Properties")
                        props.Set("org.bluez.MediaTransport1", "Volume", self.dbus.UInt16(v))
            except Exception as e:
                print(f"[agente] volume para o celular: {e}", flush=True)
            return False
        if self.bus:
            self.GLib.idle_add(_faz)

    def _registra(self):
        try:
            mgr = self.dbus.Interface(self.bus.get_object("org.bluez", "/org/bluez"), "org.bluez.AgentManager1")
            try:
                mgr.UnregisterAgent(self.CAMINHO)
            except Exception:
                pass
            mgr.RegisterAgent(self.CAMINHO, "DisplayYesNo")
            mgr.RequestDefaultAgent(self.CAMINHO)
            self.pronto = True
            print("[agente] registrado como agente padrao do bluez", flush=True)
        except Exception as e:
            self.pronto = False
            print(f"[agente] falhou ao registrar: {e}", flush=True)
        return False

    def _nome(self, device):
        try:
            props = self.dbus.Interface(self.bus.get_object("org.bluez", device), "org.freedesktop.DBus.Properties")
            return str(props.Get("org.bluez.Device1", "Alias"))
        except Exception:
            return str(device).rsplit("dev_", 1)[-1].replace("_", ":")

    def _mostra(self, device, codigo, tipo):
        with lock:
            state["pin"] = {"aparelho": self._nome(device), "codigo": codigo, "tipo": tipo}
        in_thread(publish_state)
        self.GLib.timeout_add_seconds(30, lambda: (self._limpa(), False)[1])

    def _pede(self, device, codigo, ok, err):
        self._limpa(cancelado=True)
        tid = self.GLib.timeout_add_seconds(PIN_TIMEOUT, lambda: (self.responder(False), False)[1])
        with lock:
            self.pendente = (ok, err, tid)
            state["pin"] = {"aparelho": self._nome(device), "codigo": codigo, "tipo": "confirmar"}
        print(f"[agente] confirmar pareamento: {state['pin']}", flush=True)
        in_thread(publish_state)

    def _limpa(self, cancelado=False):
        with lock:
            p, self.pendente = self.pendente, None
            state["pin"] = None
        if p and cancelado:
            try:
                self.GLib.source_remove(p[2])
            except Exception:
                pass
        in_thread(publish_state)

    def responder(self, aceitar):
        """Chamado pelo HA ou pela tela (qualquer thread)."""
        def _faz():
            with lock:
                p, self.pendente = self.pendente, None
                state["pin"] = None
            if p:
                try:
                    self.GLib.source_remove(p[2])
                except Exception:
                    pass
                if aceitar:
                    p[0]()
                else:
                    p[1](self.dbus.DBusException("Recusado na caixinha", name="org.bluez.Error.Rejected"))
                print(f"[agente] pareamento {'aceito' if aceitar else 'recusado'}", flush=True)
            in_thread(publish_state)
            return False
        if self.bus:
            self.GLib.idle_add(_faz)

    def parear(self, mac):
        """Pair() pela nossa conexao: assim os pedidos de PIN chegam neste agente."""
        resultado = {}
        feito = threading.Event()

        def _faz():
            caminho = None
            try:
                om = self.dbus.Interface(self.bus.get_object("org.bluez", "/"), "org.freedesktop.DBus.ObjectManager")
                for path, ifs in om.GetManagedObjects().items():
                    d = ifs.get("org.bluez.Device1")
                    if d and str(d.get("Address", "")).upper() == mac:
                        caminho = path
                        break
                if not caminho:
                    resultado["r"] = (False, "aparelho nao encontrado (procure de novo)")
                    feito.set(); return False
                dev = self.dbus.Interface(self.bus.get_object("org.bluez", caminho), "org.bluez.Device1")
                dev.Pair(reply_handler=lambda: (resultado.update(r=(True, "")), feito.set()),
                         error_handler=lambda e: (resultado.update(r=(False, str(e))), feito.set()),
                         timeout=60)
            except Exception as e:
                resultado["r"] = (False, str(e)); feito.set()
            return False

        self.GLib.idle_add(_faz)
        feito.wait(70)
        return resultado.get("r", (False, "tempo esgotado"))

    def visivel(self, ligar):
        def _faz():
            try:
                props = self.dbus.Interface(self.bus.get_object("org.bluez", "/org/bluez/hci0"),
                                            "org.freedesktop.DBus.Properties")
                props.Set("org.bluez.Adapter1", "Pairable", self.dbus.Boolean(True))
                props.Set("org.bluez.Adapter1", "DiscoverableTimeout", self.dbus.UInt32(VISIVEL_SEGUNDOS))
                props.Set("org.bluez.Adapter1", "Discoverable", self.dbus.Boolean(bool(ligar)))
            except Exception as e:
                print(f"[agente] visivel: {e}", flush=True)
            return False
        if self.bus:
            self.GLib.idle_add(_faz)

    def apelido(self, nome):
        def _faz():  # (no laco do GLib, como o visivel)
            try:
                props = self.dbus.Interface(self.bus.get_object("org.bluez", "/org/bluez/hci0"),
                                            "org.freedesktop.DBus.Properties")
                props.Set("org.bluez.Adapter1", "Alias", self.dbus.String(nome))
            except Exception as e:  # noqa: BLE001 - sem adaptador / bluez parado
                print(f"[bt] apelido: {e}", flush=True)
            return False
        if self.pronto:
            self.GLib.idle_add(_faz)

    def esta_visivel(self):
        try:
            props = self.dbus.Interface(self.bus.get_object("org.bluez", "/org/bluez/hci0"),
                                        "org.freedesktop.DBus.Properties")
            return bool(props.Get("org.bluez.Adapter1", "Discoverable"))
        except Exception:
            return False


agente = Agente()


# ---------------------------------------------------------------- MQTT / Home Assistant
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=NODE)
if MQTT_USER:
    client.username_pw_set(MQTT_USER, MQTT_PASS)
client.will_set(f"{BASE}/disponivel", "offline", retain=True)


def entity(component, key, name, extra):
    cfg = {
        "name": name,
        "unique_id": f"{NODE}_{key}",
        "object_id": f"caixinha_{key}" if LEGADO else f"{NODE}_{key}",
        "device": DEVICE,
        "availability_topic": f"{BASE}/disponivel",
        **extra,
    }
    client.publish(f"{DISC}/{component}/{NODE}/{key}/config", json.dumps(cfg), retain=True)


def publish_discovery():
    with lock:
        sinks = dict(state["sinks"])
        nearby = dict(state["nearby"])
        paired = dict(state["paired"])
    entity("select", "saida", "Saída de áudio", {
        "icon": "mdi:speaker", "command_topic": f"{BASE}/saida/set", "state_topic": f"{BASE}/saida",
        "options": list(sinks.values()) or [NADA],
    })
    entity("number", "volume", "Volume", {
        "icon": "mdi:volume-high", "command_topic": f"{BASE}/volume/set", "state_topic": f"{BASE}/volume",
        "min": 0, "max": 100, "step": 1, "mode": "slider", "unit_of_measurement": "%",
    })
    entity("text", "tocar", "Tocar música", {
        "icon": "mdi:music-note-plus", "command_topic": f"{BASE}/tocar/set", "state_topic": f"{BASE}/tocar",
        "min": 0, "max": 255,
    })
    entity("button", "procurar", "Procurar dispositivos Bluetooth", {
        "icon": "mdi:bluetooth-audio", "command_topic": f"{BASE}/procurar",
    })
    entity("select", "parear", "Parear / conectar", {
        "icon": "mdi:bluetooth-connect", "command_topic": f"{BASE}/parear/set", "state_topic": f"{BASE}/parear",
        "options": [NADA] + [label(m, n) for m, n in nearby.items()],
    })
    entity("button", "desconectar", "Desconectar Bluetooth", {
        "icon": "mdi:bluetooth-off", "command_topic": f"{BASE}/desconectar",
    })
    entity("select", "esquecer", "Esquecer dispositivo", {
        "icon": "mdi:delete", "command_topic": f"{BASE}/esquecer/set", "state_topic": f"{BASE}/esquecer",
        "options": [NADA] + [label(m, n) for m, n in paired.items()],
    })
    entity("sensor", "bluetooth", "Bluetooth", {"icon": "mdi:bluetooth", "state_topic": f"{BASE}/bluetooth"})
    entity("switch", "visivel", "Visível para parear", {
        "icon": "mdi:bluetooth-settings", "command_topic": f"{BASE}/visivel/set", "state_topic": f"{BASE}/visivel",
    })
    entity("text", "moonlight_pin", "PIN do Moonlight", {
        "icon": "mdi:dialpad", "command_topic": f"{BASE}/moonlight_pin/set", "state_topic": f"{BASE}/moonlight_pin",
        "min": 0, "max": 4, "pattern": "^[0-9]{0,4}$",
    })
    entity("sensor", "moonlight", "Pareamento Moonlight", {
        "icon": "mdi:monitor-share", "state_topic": f"{BASE}/moonlight",
    })
    # entidades antigas (PIN do Bluetooth no HA): o pareamento Bluetooth e confirmado na tela
    for comp, chave in (("sensor", "pin"), ("button", "pin_aceitar"), ("button", "pin_recusar")):
        client.publish(f"{DISC}/{comp}/{NODE}/{chave}/config", "", retain=True)
    entity("switch", "mpd", "Saída do MPD", {
        "icon": "mdi:music-box", "command_topic": f"{BASE}/mpd/set", "state_topic": f"{BASE}/mpd",
    })
    # Spotify Connect removido (librespot nao toca mais com esta conta): apaga a entidade antiga do HA
    client.publish(f"{DISC}/switch/{NODE}/spotify/config", "", retain=True)
    client.publish(f"{BASE}/spotify", "", retain=True)
    # tocando agora (vem da central: MPRIS + MPD) e controles de midia
    entity("sensor", "faixa", "Tocando agora", {
        "icon": "mdi:music-note", "state_topic": f"{BASE}/faixa",
        "value_template": "{{ (value_json.titulo or '—')[:250] }}",
        "json_attributes_topic": f"{BASE}/faixa",
    })
    entity("image", "capa", "Capa", {
        "icon": "mdi:album", "image_topic": f"{BASE}/capa", "content_type": "image/jpeg",
    })
    for chave, nome, icone_, metodo in (("anterior", "Faixa anterior", "mdi:skip-previous", "Previous"),
                                        ("tocar_pausar", "Tocar / pausar", "mdi:play-pause", "PlayPause"),
                                        ("proxima", "Próxima faixa", "mdi:skip-next", "Next")):
        entity("button", chave, nome, {"icon": icone_, "command_topic": f"{BASE}/midia/set",
                                       "payload_press": metodo})


def texto_bt():
    with lock:
        conn, scanning = state["connected"], state["scanning"]
    if scanning:
        return "Procurando…"
    return f"Conectado: {conn[1]}" if conn else "Desconectado"


def texto_pin():
    with lock:
        p = state["pin"]
    if not p or p.get("link"):
        return NADA
    return f"{p['codigo']} – {p['aparelho']}" if p["codigo"] else f"Autorizar {p['aparelho']}?"


def publish_state():
    with lock:
        sinks = dict(state["sinks"])
        visivel, mpd = state["visivel"], state["mpd"]
    if not client.is_connected():
        return
    client.publish(f"{BASE}/saida", sinks.get(default_sink(), NADA), retain=True)
    vol = get_volume()
    if vol is not None:
        client.publish(f"{BASE}/volume", str(vol), retain=True)
    client.publish(f"{BASE}/bluetooth", texto_bt(), retain=True)
    client.publish(f"{BASE}/parear", NADA, retain=True)
    client.publish(f"{BASE}/esquecer", NADA, retain=True)
    client.publish(f"{BASE}/visivel", "ON" if visivel else "OFF", retain=True)
    client.publish(f"{BASE}/moonlight", texto_moonlight()[:255], retain=True)
    client.publish(f"{BASE}/moonlight_pin", "", retain=True)
    if mpd is not None:
        client.publish(f"{BASE}/mpd", "ON" if mpd else "OFF", retain=True)
    publish_faixa()
    publish_pin()


def faixa_json():
    with lock:
        t = dict(state["tocando"] or {})
    return {"player": t.get("player", ""), "estado": t.get("estado", "Stopped"),
            "titulo": t.get("titulo", ""), "artista": t.get("artista", ""), "tem_capa": bool(capa["jpeg"]),
            "pos": round(t.get("pos", 0) + (time.time() - t["em"] if t.get("em") and t.get("estado") == "Playing" else 0)),
            "dur": round(t.get("dur", 0))}


def publish_faixa():
    if client.is_connected():
        client.publish(f"{BASE}/faixa", json.dumps(faixa_json(), ensure_ascii=False), retain=True)


def publish_pin():
    """PIN de pareamento Bluetooth para telas externas: {"aparelho", "codigo", "tipo"} ou {} (nenhum)."""
    with lock:
        p = dict(state["pin"] or {})
    if p.get("link"):      # o link da Casa e so para a tela da caixinha
        p = {}
    if client.is_connected():
        client.publish(f"{BASE}/pin", json.dumps(p, ensure_ascii=False), retain=True)


def publish_capa():
    if client.is_connected():
        client.publish(f"{BASE}/capa", capa["jpeg"], retain=True)  # vazio = sem capa


def midia(metodo):
    """Comando de midia (HA/telinha): a central (dona do MPRIS na sessao do sway) busca em GET /midia."""
    if metodo not in MIDIA_OK:
        return
    with midia_cond:
        midia_fila.append(metodo)
        del midia_fila[:-5]
        midia_cond.notify_all()


def midia_espera(segundos, vivo=lambda: True):
    """vivo(): quem pediu ainda esta la? Se desistiu, o comando fica na fila para o proximo pedido (a tela liga de novo logo)."""
    with midia_cond:
        if not midia_fila:
            midia_cond.wait(segundos)
        if not vivo():
            return []
        itens = list(midia_fila)
        midia_fila.clear()
    return itens


_last_disc = {"v": None}
_last_saida = {"v": None}


def refresh_all():
    refresh_bt()
    monitor_som.confere()
    sinks = list_sinks()
    # O Sunshine (Moonlight/web) troca a saida padrao para a virtual dele ao transmitir; a caixinha e o
    # alto-falante da casa, entao o som volta para a saida escolhida (caixa USB ou Bluetooth).
    atual = default_sink() or ""
    if atual.startswith("sink-sunshine"):
        alvo = ESCOLHIDA["v"] if ESCOLHIDA["v"] in sinks else LOCAL_SINK
        if alvo in sinks:
            set_output(alvo)
    # cada saida guarda o seu volume: trocou (pela pessoa, ou porque o monitor saiu), a barra da tela mostra o da nova
    atual, antes = default_sink(), _last_saida["v"]
    if atual:
        _last_saida["v"] = atual
        if antes not in (None, atual) and (vol := get_volume()) is not None:
            VOL_TELA.poe(vol)
    mpd = mpd_ativo()
    visivel = agente.esta_visivel() if agente.pronto else False
    with lock:
        state.update(sinks=sinks, mpd=mpd, visivel=visivel)
        sig = json.dumps([sorted(sinks.values()), sorted(state["nearby"]), sorted(state["paired"])])
    if client.is_connected() and sig != _last_disc["v"]:
        _last_disc["v"] = sig
        publish_discovery()
    publish_state()


def in_thread(fn, *a):
    threading.Thread(target=fn, args=a, daemon=True).start()


# ---------------------------------------------------------------- YT Music (API Server do app, so em 127.0.0.1)
# Busca e toca musicas a pedido da telinha (MQTT ytmusic/buscar|tocar|fila -> ytmusic/resultados).
# O plugin "API Server" do YouTube Music fica ligado em 127.0.0.1:26538, com o cliente "caixinha-bt" ja autorizado.
YTM = "http://127.0.0.1:26538"
YTM_CLIENTE = "caixinha-bt"
_ytm_token = {"v": None}


def ytm(metodo, caminho, dados=None):
    import urllib.error
    import urllib.request
    for tentativa in (1, 2):
        if not _ytm_token["v"]:
            req = urllib.request.Request(f"{YTM}/auth/{YTM_CLIENTE}", method="POST")
            with urllib.request.urlopen(req, timeout=8) as r:
                _ytm_token["v"] = json.loads(r.read())["accessToken"]
        req = urllib.request.Request(YTM + caminho, method=metodo,
                                     data=json.dumps(dados).encode() if dados is not None else None,
                                     headers={"Authorization": f"Bearer {_ytm_token['v']}",
                                              "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                corpo = r.read()
                return json.loads(corpo) if corpo else None
        except urllib.error.HTTPError as e:
            if e.code == 401 and tentativa == 1:  # token velho (o app reiniciou): pede outro
                _ytm_token["v"] = None
                continue
            raise


def _ytm_itens(resposta, limite=10):
    """Resposta crua do YouTube Music -> [{"id", "t" (titulo), "a" (artista/detalhes)}]; musicas primeiro."""
    itens, vistos = [], set()

    def texto(col):
        runs = col.get("musicResponsiveListItemFlexColumnRenderer", {}).get("text", {}).get("runs", [])
        return "".join(x.get("text", "") for x in runs)

    def anda(o):
        if isinstance(o, dict):
            r = o.get("musicResponsiveListItemRenderer")
            if r:
                cols = r.get("flexColumns", [])
                vid = (r.get("playlistItemData") or {}).get("videoId")
                for run in (cols[0].get("musicResponsiveListItemFlexColumnRenderer", {}).get("text", {}).get("runs", [])
                            if cols else []):
                    vid = vid or run.get("navigationEndpoint", {}).get("watchEndpoint", {}).get("videoId")
                if vid and vid not in vistos and cols:
                    vistos.add(vid)
                    sub = texto(cols[1]) if len(cols) > 1 else ""
                    musica = sub.startswith(("Música", "Song"))
                    for pre in ("Música • ", "Song • ", "Vídeo • ", "Video • "):
                        sub = sub.replace(pre, "", 1) if sub.startswith(pre) else sub
                    itens.append({"id": vid, "t": texto(cols[0])[:90], "a": sub[:90], "m": musica})
            for v in o.values():
                anda(v)
        elif isinstance(o, list):
            for v in o:
                anda(v)

    anda(resposta)
    itens.sort(key=lambda x: not x["m"])  # musicas antes dos videos
    return [{k: v for k, v in x.items() if k != "m"} for x in itens[:limite]]


_ytm_busca = {"n": 0}
_ytm_acordando = threading.Lock()


def ytm_acorda(como="abrir_minimizado", ao_abrir=None, calado=False):
    """App fechado: abre (na barra, sem tapar a tela) e espera ele poder tocar. -> False se nao abriu.
    calado: foi so uma busca, entao nao deixa a ultima musica voltar a tocar sozinha."""
    if not _ytm_acordando.locked() and _ytm_vivo():
        return True
    if ao_abrir:
        ao_abrir()
    with _ytm_acordando:        # o segundo pedido espera o primeiro abrir
        if _ytm_vivo():
            return True
        print("[ytmusic] fechado: abrindo", flush=True)
        if not central_acao(como, "ytmusic"):
            return False
        fim, vivo = time.time() + 45, 0
        while time.time() < fim:
            time.sleep(0.5)
            try:
                pronto = bool(_ytm_fila_ids()) or bool((ytm("GET", "/api/v1/song") or {}).get("videoId"))
            except Exception:
                continue
            vivo = vivo or time.time()
            if pronto or time.time() - vivo > 8:        # sem nada na fila tambem serve, depois de um tempo
                break
        if not vivo:
            return False
        time.sleep(3)       # a API responde antes de o player aceitar musica
        ate = time.time() + 4
        while calado and time.time() < ate:
            try:
                if (ytm("GET", "/api/v1/song") or {}).get("isPaused") is False:
                    ytm("POST", "/api/v1/pause")
                    break
            except Exception:
                pass
            time.sleep(0.3)
        return True


def ytm_buscar(q):
    """A resposta leva a pergunta inteira de volta: quem pediu so aceita a dele. Se chegou outra busca no meio, esta nao publica."""
    with lock:
        _ytm_busca["n"] += 1
        vez = _ytm_busca["n"]
    q = (q or "").strip()

    def abrindo():
        client.publish(f"{BASE}/ytmusic/resultados", json.dumps({"q": q, "abrindo": True}, ensure_ascii=False))
    try:
        if q and not ytm_acorda(ao_abrir=abrindo, calado=True):
            raise RuntimeError("o app nao abriu")
        if vez != _ytm_busca["n"]:      # ja pediram outra enquanto abria
            return
        itens = _ytm_itens(ytm("POST", "/api/v1/search", {"query": q[:80]})) if q else []
        saida = {"q": q, "itens": itens}
    except Exception as e:
        print(f"[ytmusic] busca: {e}", flush=True)
        saida = {"q": q, "itens": [], "erro": "O YT Music não abriu. Tente de novo." if isinstance(e, RuntimeError) else "O YT Music não respondeu. Tente de novo."}
    if vez == _ytm_busca["n"]:
        client.publish(f"{BASE}/ytmusic/resultados", json.dumps(saida, ensure_ascii=False))


def ytm_tocar(video_id, ja=True):
    """ja=True: toca agora; False: vai para o fim da fila."""
    if not re.fullmatch(r"[A-Za-z0-9_-]{6,20}", video_id or ""):
        return
    if not ytm_acorda():
        central_acao("aviso", "O YT Music não abriu")
        return
    try:
        if ja:
            ytm_tocar_agora(video_id)
        else:
            with _ytm_vez:
                ytm("POST", "/api/v1/queue", {"videoId": video_id, "insertPosition": "INSERT_AT_END"})
    except Exception as e:
        print(f"[ytmusic] tocar {video_id}: {e}", flush=True)


# ---------------------------------------------------------------- agente de IA do HA: abrir apps e pedir musica
# MQTT app/abrir <nome>  -> abre app/pagina na central (mesma acao D-Bus do abrir-pagina)
# MQTT ytmusic/pedir <texto> -> busca no YT Music e toca a 1a musica (abre o app se estiver fechado)
def _sem_acento(s):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", str(s or "").lower()) if unicodedata.category(c) != "Mn").strip()


APPS_IA = {  # apelido falado -> ident da central (multimidia.py: APPS, PAGINAS, .desktop)
    "inicio": "inicio", "tela inicial": "inicio", "home": "inicio", "menu": "inicio",
    "youtube music": "ytmusic", "yt music": "ytmusic", "youtube": "ytmusic", "ytmusic": "ytmusic", "musica": "ytmusic",
    "radio": "radio", "shortwave": "radio",
    "camera": "cameras", "cameras": "cameras", "frigate": "cameras",
    "casa": "casa", "home assistant": "casa", "painel casa": "casa",
    "bluetooth": "bluetooth", "ajustes": "ajustes", "configuracoes": "ajustes", "configuracao": "ajustes",
    "links": "links", "navegador": "chromium", "chromium": "chromium", "chrome": "chromium", "internet": "chromium",
    "painel": "painel",
}


def central_acao(acao, valor):
    """Chama uma acao da central (org.gtk.Actions.Activate em br.casa.multimidia)."""
    env = dict(os.environ)
    try:
        env["DBUS_SESSION_BUS_ADDRESS"] = open("/run/som/sessao-dbus").read().strip()
        r = subprocess.run(["gdbus", "call", "--session", "--dest", "br.casa.multimidia",
                            "--object-path", "/br/casa/multimidia", "--method", "org.gtk.Actions.Activate",
                            acao, f"[<{json.dumps(str(valor), ensure_ascii=False)}>]", "{}"],
                           env=env, capture_output=True, text=True, timeout=8)
        if r.returncode:
            print(f"[central] {acao} {valor}: {r.stderr.strip()}", flush=True)
        return r.returncode == 0
    except Exception as e:
        print(f"[central] {acao} {valor}: {e}", flush=True)
        return False


class VolumeNaTela:
    """O volume mudou por fora (PC, web, Home Assistant): a tela mostra na hora, sem esperar a releitura dela.
    Uma chamada por vez e so o ultimo valor; quando a barra para, avisa o MQTT uma vez."""

    def __init__(self):
        self.trava, self.v, self.indo, self.calma = threading.Lock(), None, False, None

    def poe(self, v):
        with self.trava:
            self.v = max(0, min(100, int(round(float(v)))))
            comeca, self.indo = not self.indo, True
            if self.calma:
                self.calma.cancel()
            self.calma = threading.Timer(.4, self._parou, (self.v,))
            self.calma.daemon = True
            self.calma.start()
        if comeca:
            in_thread(self._leva)

    def _leva(self):
        while True:
            with self.trava:
                v, self.v = self.v, None
                if v is None:
                    self.indo = False
                    return
            central_acao("pc", f"volume={v}")

    def _parou(self, v):
        print(f"[comando] volume = {v}", flush=True)
        publish_state()


VOL_TELA = VolumeNaTela()


def app_abrir(nome):
    chave = _sem_acento(nome)
    ident = APPS_IA.get(chave) or next((v for k, v in APPS_IA.items() if k in chave), None) or chave.replace(" ", "")
    ok = central_acao("abrir", ident)
    client.publish(f"{BASE}/app", ident if ok else f"erro: {nome}"[:255], retain=True)


def _ytm_vivo():
    import urllib.request
    try:
        urllib.request.urlopen(f"{YTM}/doc", timeout=3).read(1)
        return True
    except Exception:
        return False


_PALAVRAS_VAZIAS = {"de", "da", "do", "das", "dos", "a", "o", "as", "os", "e", "na", "no", "em", "um", "uma",
                    "the", "musica", "cancao", "som", "toca", "tocar", "coloca", "ouvir", "youtube", "music"}


def _palavras(s):
    return [p for p in re.split(r"[^a-z0-9]+", _sem_acento(s)) if p]


def _ytm_card(resposta):
    """'Melhor resultado' do YouTube Music (musicCardShelfRenderer), se for musica/video."""
    def acha(o):
        if isinstance(o, dict):
            if "musicCardShelfRenderer" in o:
                return o["musicCardShelfRenderer"]
            for v in o.values():
                r = acha(v)
                if r:
                    return r
        elif isinstance(o, list):
            for v in o:
                r = acha(v)
                if r:
                    return r
        return None
    c = acha(resposta)
    if not c:
        return None
    runs = c.get("title", {}).get("runs", [])
    vid = next((r.get("navigationEndpoint", {}).get("watchEndpoint", {}).get("videoId") for r in runs
                if r.get("navigationEndpoint", {}).get("watchEndpoint")), None)
    if not vid:
        return None  # melhor resultado e artista/album/playlist
    sub = "".join(r.get("text", "") for r in c.get("subtitle", {}).get("runs", []))
    partes = [p.strip() for p in sub.split("•")]
    artista = partes[1] if len(partes) > 1 else sub
    return {"id": vid, "t": "".join(r.get("text", "") for r in runs)[:90], "a": artista[:90]}


def _ytm_melhor(resposta, q):
    """Escolhe o resultado que mais bate com o pedido (titulo pesa mais que artista)."""
    qp = set(_palavras(q)) - _PALAVRAS_VAZIAS
    cands = []
    card = _ytm_card(resposta)
    if card:
        cands.append(dict(card, card=True))
    cands += [dict(x, card=False) for x in _ytm_itens(resposta, 15)]
    if not cands:
        return None

    def nota(i_c):
        i, c = i_c
        tp, ap = set(_palavras(c["t"])), set(_palavras(c["a"]))
        n = 2.0 * len(qp & tp) + 1.0 * len(qp & (ap - tp)) + (1.5 if c["card"] else 0) - 0.05 * i
        if tp and (tp - _PALAVRAS_VAZIAS) <= qp:
            n += 1.0  # o titulo inteiro esta no pedido
        if qp and qp <= ap:
            n += 2.5  # pedido so pelo artista ("toca Djavan"): musica do proprio artista
        if re.search(r"epis[oó]dio|episode|podcast", c["a"].lower()):
            n -= 5  # podcast nao e musica
        for extra in ("vivo", "live", "cover", "karaoke", "instrumental", "remix", "acustico"):
            if extra in tp and extra not in qp:
                n -= 0.7
        return n
    return max(enumerate(cands), key=nota)[1]


def _ytm_fila_ids():
    """[(indice, {videoIds}, selecionado)] da fila atual."""
    out = []
    for i, it in enumerate((ytm("GET", "/api/v1/queue") or {}).get("items", [])):
        rs = []
        if "playlistPanelVideoRenderer" in it:
            rs.append(it["playlistPanelVideoRenderer"])
        w = it.get("playlistPanelVideoWrapperRenderer") or {}
        if w:
            rs.append((w.get("primaryRenderer") or {}).get("playlistPanelVideoRenderer") or {})
            for cp in w.get("counterpart") or []:
                rs.append(((cp.get("counterpartRenderer") or {}).get("playlistPanelVideoRenderer")) or {})
        ids = {r.get("videoId") for r in rs if r.get("videoId")}
        out.append((i, ids, any(r.get("selected") for r in rs)))
    return out


_ytm_vez = threading.Lock()     # um pedido por vez na fila do app
_ytm_alvo = {"n": 0}


def _ytm_e(video_id):
    """O app esta mesmo nesta musica? (ele pode trocar o clipe pela versao de audio, que tem outro id)"""
    sel = next((ids for _i, ids, s in _ytm_fila_ids() if s), set())
    return video_id in sel or (ytm("GET", "/api/v1/song") or {}).get("videoId") == video_id


def ytm_tocar_agora(video_id):
    """Poe na fila logo depois da atual, espera ela aparecer, pula para o lugar exato e confere o que ficou tocando.
    Antes era "poe, espera 0,6 s e proxima": com a fila atrasada, a proxima ainda era outra musica.
    Cliques seguidos: vale o ultimo, os anteriores desistem no meio."""
    with lock:
        _ytm_alvo["n"] += 1
        vez = _ytm_alvo["n"]

    def velho():
        return vez != _ytm_alvo["n"]
    with _ytm_vez:
        if velho():
            return False
        if _ytm_e(video_id):     # ja e a musica da vez
            ytm("POST", "/api/v1/play")
            return True
        ytm("POST", "/api/v1/queue", {"videoId": video_id, "insertPosition": "INSERT_AFTER_CURRENT_VIDEO"})
        for tentativa in range(3):
            alvo, ate = None, time.time() + 6
            while alvo is None and time.time() < ate and not velho():
                fila = _ytm_fila_ids()
                atual = next((i for i, _ids, sel in fila if sel), -1)
                achados = [i for i, ids, _sel in fila if video_id in ids]
                if achados:
                    alvo = min((i for i in achados if i > atual), default=achados[-1])
                else:
                    time.sleep(0.15)
            if velho():
                return False
            if alvo is None:
                print(f"[ytmusic] {video_id} nao apareceu na fila", flush=True)
                return False
            ytm("PATCH", "/api/v1/queue", {"index": alvo})
            ate = time.time() + 3
            while time.time() < ate and not velho():
                if _ytm_e(video_id):
                    ytm("POST", "/api/v1/play")
                    return True
                time.sleep(0.2)
            if velho():
                return False
            print(f"[ytmusic] tentativa {tentativa + 1}: ainda nao e {video_id}", flush=True)
    return False


def ytm_pedir(q):
    q = (q or "").strip()[:80]
    if not q:
        return
    if not ytm_acorda("abrir"):
        client.publish(f"{BASE}/ytmusic/pedido", json.dumps({"q": q, "erro": "o YT Music não abriu"}, ensure_ascii=False), retain=True)
        central_acao("aviso", "O YT Music não abriu")
        return
    try:
        it = _ytm_melhor(ytm("POST", "/api/v1/search", {"query": q}), q)
    except Exception as e:
        print(f"[ytmusic] pedir {q}: {e}", flush=True)
        it = None
    if not it:
        client.publish(f"{BASE}/ytmusic/pedido", json.dumps({"q": q, "erro": "nada encontrado"}, ensure_ascii=False), retain=True)
        central_acao("aviso", f"YT Music: nada encontrado para {q}")
        return
    print(f"[ytmusic] pedir '{q}' -> {it['t']} - {it['a']} ({it['id']})", flush=True)
    try:
        ytm_tocar_agora(it["id"])
    except Exception as e:
        print(f"[ytmusic] tocar {it['id']}: {e}", flush=True)
    client.publish(f"{BASE}/ytmusic/pedido", json.dumps({"q": q, "titulo": it["t"], "artista": it["a"], "id": it["id"]},
                                                        ensure_ascii=False), retain=True)
    central_acao("aviso", f"Tocando {it['t']} - {it['a']}")


# ---------------------------------------------------------------- comandos (HA e tela)
PC = None      # o conector do app do Windows (pc.py), quando subiu


def comando(nome, valor=""):
    valor = (valor or "").strip() if isinstance(valor, str) else valor
    if nome == "tocando":  # da central, a cada mudanca de faixa/estado (sem log: e frequente)
        v = valor if isinstance(valor, dict) else {}
        with lock:
            state["tocando"] = {k: str(v.get(k) or "")[:300] for k in ("player", "estado", "titulo", "artista")}
            state["tocando"].update({k: round(float(v.get(k) or 0), 1) for k in ("pos", "dur")}, em=time.time())
        publish_faixa()
        return
    if nome == "capa":  # da central: {"url": artUrl, "jpeg": base64 ("" = sem capa)}
        import base64
        v = valor if isinstance(valor, dict) else {}
        try:
            jpeg = base64.b64decode(v.get("jpeg") or "")
        except ValueError:
            jpeg = b""
        if jpeg[:2] not in (b"", b"\xff\xd8") or len(jpeg) > 64 * 1024:
            jpeg = b""
        if jpeg != capa["jpeg"]:
            capa.update(jpeg=jpeg, url=v.get("url"))
            publish_capa()
            publish_faixa()
        return
    if nome == "camera_aviso":  # da central: deteccao do Frigate, para a telinha
        v = valor if isinstance(valor, dict) else {}
        telinha_.aviso_camera(str(v.get("cam") or ""), str(v.get("texto") or "")[:60], str(v.get("icone") or ""))
        return
    if nome == "central":  # da central: descanso, Modo Musica e avisos, para a telinha andar junto
        telinha_.central(valor if isinstance(valor, dict) else {})
        return
    if nome != "volume":  # arrastando a barra chegam varios por segundo
        print(f"[comando] {nome} = {valor}", flush=True)
    if nome == "renomear":
        renomeia(valor)
    elif nome == "midia":
        midia(str(valor))
    elif nome == "saida":
        with lock:
            sinks = dict(state["sinks"])
        alvo = valor if valor in sinks else next((k for k, v in sinks.items() if v == valor), None)
        if not alvo and valor:  # nome aproximado (agente de IA): parte do nome, sem acento
            vv = _sem_acento(valor)
            alvo = next((k for k, v in sinks.items() if vv in _sem_acento(v) or vv in _sem_acento(k)), None)
        if alvo:
            set_output(alvo)
        in_thread(refresh_all)
    elif nome == "volume":
        try:
            set_volume(valor)
            VOL_TELA.poe(valor)
            agente.volume_para_celular(float(valor))
        except (TypeError, ValueError):
            pass
    elif nome == "tocar":
        in_thread(ytm_pedir, str(valor or ""))
    elif nome == "procurar":
        in_thread(scan)
    elif nome == "parear":
        mac = mac_from_label(valor)
        if mac:
            in_thread(pair_connect, mac)
    elif nome == "conectar":
        mac = mac_from_label(valor)
        if mac:
            in_thread(connect_only, mac)
    elif nome == "desconectar":
        in_thread(disconnect)
    elif nome == "esquecer":
        mac = mac_from_label(valor)
        if mac:
            in_thread(forget, mac)
    elif nome == "visivel":
        agente.visivel(str(valor).upper() in ("ON", "1", "TRUE"))
        with lock:
            state["visivel"] = str(valor).upper() in ("ON", "1", "TRUE")
        in_thread(publish_state)
    elif nome == "pin":
        agente.responder(str(valor).lower() in ("aceitar", "on", "1", "true", "sim"))
    elif nome == "casa_link":  # link para o app do Windows de quem so quer a Casa (pc.py). valor "fim" = nao vale mais
        if PC and valor == "fim":
            PC.con.tira_link()
        elif PC:
            PC.con.cria_link(_meu_ip())
    elif nome == "ytbuscar":
        in_thread(ytm_buscar, valor)
    elif nome == "yttocar":
        in_thread(ytm_tocar, valor, True)
    elif nome == "ytfila":
        in_thread(ytm_tocar, valor, False)
    elif nome == "ytpedir":
        in_thread(ytm_pedir, valor)
    elif nome == "abrir":
        in_thread(app_abrir, valor)
    elif nome == "bt_ligado":
        in_thread(lambda: (bt_ligar(str(valor).upper() in ("ON", "1", "TRUE")), refresh_all()))
    elif nome == "mpd":
        mpd_definir(str(valor).upper() in ("ON", "1", "TRUE"))
        in_thread(refresh_all)


TOPICOS = {
    "saida/set": "saida", "volume/set": "volume", "procurar": "procurar", "parear/set": "parear",
    "desconectar": "desconectar", "esquecer/set": "esquecer", "visivel/set": "visivel",
    "mpd/set": "mpd", "midia/set": "midia", "pin/set": "pin",
    "ytmusic/buscar": "ytbuscar", "ytmusic/tocar": "yttocar", "ytmusic/fila": "ytfila",
    "ytmusic/pedir": "ytpedir", "app/abrir": "abrir",
}


def on_message(_c, _u, msg):
    payload = msg.payload.decode("utf8", "ignore").strip()
    sub = msg.topic[len(BASE) + 1:]
    if sub == "tocar/set":
        comando("tocar", payload)
    elif sub == "moonlight_pin/set":
        if payload:
            in_thread(moonlight_pin, payload)
    elif sub == "pin/aceitar":
        comando("pin", "aceitar")
    elif sub == "pin/recusar":
        comando("pin", "recusar")
    elif sub in TOPICOS:
        comando(TOPICOS[sub], payload)


def on_connect(c, _u, _f, rc, _p=None):
    print(f"[mqtt] conectado ({rc})", flush=True)
    c.publish(f"{BASE}/disponivel", "online", retain=True)
    for t in list(TOPICOS) + ["tocar/set", "pin/aceitar", "pin/recusar", "moonlight_pin/set"]:
        c.subscribe(f"{BASE}/{t}")
    _last_disc["v"] = None
    telinha_.conectou()
    in_thread(refresh_all)
    in_thread(publish_capa)


client.on_connect = on_connect
client.on_message = on_message
telinha_ = telinha.Telinha(client, BASE, central_acao)
telinha_.inicia()


# ---------------------------------------------------------------- API local (tela)
# ---------------------------------------------------------------- Bluetooth ligado/desligado (guarda a escolha)
BT_LIGADO_ARQ = "/var/lib/caixinha-bt-ligado"
_bt_ligado = {"v": True}


def bt_ligado_salvo():
    try:
        return open(BT_LIGADO_ARQ).read().strip() != "0"
    except OSError:
        return True


def bt_ligar(ligar, salvar=True):
    _bt_ligado["v"] = bool(ligar)
    if salvar:
        try:
            with open(BT_LIGADO_ARQ, "w") as f:
                f.write("1" if ligar else "0")
        except OSError as e:
            print("[bt] salvar:", e, flush=True)
    try:
        subprocess.run(["bluetoothctl", "power", "on" if ligar else "off"], capture_output=True, timeout=8)
    except Exception as e:
        print("[bt] power:", e, flush=True)


def estado_json():
    with lock:
        s = {
            "saidas": [{"id": k, "nome": v} for k, v in state["sinks"].items()],
            "proximos": [{"mac": m, "nome": n} for m, n in state["nearby"].items() if m not in state["paired"]],
            "pareados": [{"mac": m, "nome": n} for m, n in state["paired"].items()],
            "conectado": {"mac": state["connected"][0], "nome": state["connected"][1]} if state["connected"] else None,
            "procurando": state["scanning"], "visivel": state["visivel"], "pin": state["pin"],
            "mpd": state["mpd"],
            "tem_tocando": state["tocando"] is not None,  # False: servico reiniciou, a central reenvia
            "nome": IDENTIDADE.get("nome") or "Caixinha", "node": NODE,
        }
    s["saida_atual"] = default_sink()
    s["volume"] = get_volume()
    s["bluetooth"] = texto_bt() if _bt_ligado["v"] else "Desligado"
    s["bt_ligado"] = _bt_ligado["v"]
    s["mqtt"] = client.is_connected()
    return s


def midia_devolve(itens):
    """A resposta nao chegou: os comandos voltam para a frente da fila."""
    with midia_cond:
        midia_fila[:0] = itens
        del midia_fila[:-5]
        midia_cond.notify_all()


class Api(BaseHTTPRequestHandler):
    """So para os programas da caixinha. Site aberto no navegador dela nao entra: navegador manda Origin ou Sec-Fetch-Site,
    e um nome de site apontado para ca chega no Host."""
    LINKS_MAX = 64 * 1024

    def log_message(self, *a):
        pass

    def parse_request(self):
        if not super().parse_request():
            return False
        h = self.headers.get_all("Host") or []
        if len(h) == 1 and re.fullmatch(r"(127\.0\.0\.1|localhost)(:\d{1,5})?", h[0].strip(), re.I) and "Origin" not in self.headers and "Sec-Fetch-Site" not in self.headers:
            return True
        self.close_connection = True
        self._json({"erro": "Acesso recusado"}, 403)
        return False

    def _links(self, d=None):
        """Os mesmos links e as mesmas regras do /pc/links, para a pagina web."""
        import pc_mais
        try:
            self._json(pc_mais.links(d, central_acao))
        except pc_mais.Falha as e:
            self._json({"erro": str(e)}, 409)
        except (ValueError, TypeError, AttributeError):
            self._json({"erro": "Pedido inválido"}, 400)

    def _links_post(self):
        if self.headers.get_content_type() != "application/json" or "Content-Type" not in self.headers:
            return self._json({"erro": "Pedido inválido"}, 415)
        n = self.headers.get("Content-Length") or ""
        if not re.fullmatch(r"[0-9]{1,18}", n):
            return self._json({"erro": "Pedido inválido"}, 400)
        if int(n) > self.LINKS_MAX:
            return self._json({"erro": "Pedido grande demais"}, 413)
        try:
            d = json.loads(self.rfile.read(int(n)))
        except (ValueError, RecursionError):
            d = None
        if not isinstance(d, dict) or not d:
            return self._json({"erro": "Pedido inválido"}, 400)
        self._links(d)

    def _vivo(self):
        """A conexao fechada do outro lado fica pronta para ler, e vazia."""
        try:
            return not select.select([self.connection], [], [], 0)[0] or bool(self.connection.recv(1, socket.MSG_PEEK))
        except OSError:
            return False

    def _json(self, obj, code=200):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path.startswith("/estado"):
            self._json(estado_json())
        elif self.path.startswith("/midia"):  # long-poll da central: comandos de midia vindos do HA/telinha
            m = re.search(r"espera=(\d+)", self.path)
            itens = midia_espera(min(int(m.group(1)) if m else 0, 60), self._vivo)
            try:
                self._json({"comandos": itens})
            except OSError:      # a tela reiniciou no meio da espera
                self.close_connection = True
                if itens:
                    midia_devolve(itens)
        elif self.path.split("?")[0] == "/casa":  # para a pagina web, que nao alcanca o motor
            import casa_pc
            q = urllib.parse.parse_qs(self.path.partition("?")[2])
            try:
                self._json(casa_pc.le(q.get("v", [None])[0], int(q.get("espera", ["0"])[0])))
            except (ValueError, OSError):
                self.close_connection = True
        elif self.path == "/links":
            self._links()
        else:
            self._json({"erro": "?"}, 404)

    def do_POST(self):
        if self.path == "/links":
            return self._links_post()
        if self.path == "/casa":
            import casa_pc
            try:
                d = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))) or b"{}")
                return self._json(casa_pc.faz(d))
            except casa_pc.Falha as e:
                return self._json({"erro": str(e)}, 409)
            except (ValueError, TypeError, AttributeError):
                return self._json({"erro": "Pedido inválido"}, 400)
        if not self.path.startswith("/comando"):
            return self._json({"erro": "?"}, 404)
        try:
            n = int(self.headers.get("Content-Length", "0"))
            d = json.loads(self.rfile.read(n) or b"{}")
            comando(d.get("comando", ""), d.get("valor", ""))
            self._json({"ok": True})
        except Exception as e:
            self._json({"erro": str(e)}, 400)


# ---------------------------------------------------------------- nome na rede (mDNS _caixinha._tcp, porta 8096)
#   GET  /ha/info   -> id, nome, node, versao (sem segredo nenhum)
#   POST /api/...   -> a Casa da telinha, com a chave dela (casa_pc.telinha)
HA_PORTA = 8096
_avahi = {"p": None}


def _salva_identidade():
    with open(IDENT + ".tmp", "w", encoding="utf8") as f:
        json.dump(IDENTIDADE, f, ensure_ascii=False)
    os.replace(IDENT + ".tmp", IDENT)


def _meu_ip():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as so:
            so.connect(("192.0.2.1", 9))  # (nao envia nada: so escolhe a interface da rede)
            return so.getsockname()[0]
    except OSError:
        return ""


def anuncia():
    """mDNS: quem procura acha a caixinha (o nome do servico e o nome da caixinha). O avahi do container
    pode ser o do host (socket compartilhado): o endereco tem que ser o desta caixinha, com host proprio."""
    for p in _avahi.values():
        if p and p.poll() is None:
            p.terminate()
    ip = _meu_ip()
    host = f"caixinha-{IDENTIDADE['id']}.local"
    try:
        if ip:
            _avahi["h"] = subprocess.Popen(["avahi-publish", "-a", "-R", host, ip],
                                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        _avahi["p"] = subprocess.Popen(
            ["avahi-publish", "-s"] + (["-H", host] if ip else []) +
            [IDENTIDADE.get("nome") or "Caixinha", "_caixinha._tcp", str(HA_PORTA),
             f"id={IDENTIDADE['id']}", f"node={NODE}", f"versao={_versao()}"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError as e:
        print(f"[mdns] {e}", flush=True)


def renomeia(nome):
    nome = re.sub(r"\s+", " ", str(nome or "")).strip()[:40]
    if not nome or nome == IDENTIDADE.get("nome"):
        return
    IDENTIDADE["nome"] = nome
    DEVICE["name"] = nome
    try:
        _salva_identidade()
    except OSError as e:
        print(f"[nome] {e}", flush=True)
    print(f"[nome] {nome}", flush=True)
    agente.apelido(nome)  # nome que os celulares veem no Bluetooth (bluetoothctl nao funciona no container)
    anuncia()
    if client.is_connected():
        publish_discovery()  # o HA atualiza o nome do dispositivo


class ApiHA(BaseHTTPRequestHandler):
    """Porta da rede (8096): so diz o nome da caixinha e atende a Casa da telinha (casa_pc.telinha), com a chave dela."""
    protocol_version, timeout = "HTTP/1.1", 60      # a telinha reaproveita a conexao: abrir uma por pedido esgotava as dela
    def log_message(self, *a):
        pass

    def _resp(self, code, obj):
        b = obj if isinstance(obj, bytes) else json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path.startswith("/ha/info"):
            self._resp(200, {"id": IDENTIDADE["id"], "nome": IDENTIDADE.get("nome") or "Caixinha", "node": NODE,
                             "versao": _versao(), "mac": _mac(), "mqtt": bool(MQTT_HOST), "mpd_porta": MPD[1]})
        else:
            self._resp(404, {"erro": "?"})

    def do_POST(self):
        try:
            n = min(int(self.headers.get("Content-Length", "0")), 16384)
            d = json.loads(self.rfile.read(n) or b"{}")
        except (ValueError, OSError):
            self.close_connection = True
            return self._resp(400, {"erro": "json"})
        if self.path == "/api/template" or self.path.startswith("/api/services/"):
            import casa_pc
            r = casa_pc.telinha(self.path, d, self.headers.get("Authorization")) if isinstance(d, dict) else None
            return self._resp(*(r or (404, {"erro": "?"})))
        self._resp(404, {"erro": "?"})


class _ParaPC:
    """O que o conector do app do Windows (pc.py) usa daqui."""
    def info(self):
        return {"id": IDENTIDADE["id"], "nome": IDENTIDADE.get("nome") or "Caixinha", "versao": _versao()}

    def estado(self):
        s = estado_json()
        if (s.get("pin") or {}).get("tipo") == "pc":
            s["pin"] = None  # codigo de pareamento de rede: so na tela da caixinha
        with lock:
            s["tocando"] = dict(state["tocando"] or {})
        s["capa"] = str(len(capa["jpeg"])) + "-" + str(abs(hash(capa["jpeg"]))) if capa["jpeg"] else ""
        s["agora"] = time.time()
        return s

    def capa(self):
        return capa["jpeg"]

    def comando(self, nome, valor):
        comando(nome, valor)

    def acao(self, acao, valor):
        return central_acao(acao, valor)

    def tem_pin(self):
        return state["pin"] is not None

    def pin(self, p):
        with lock:
            if p or (state["pin"] or {}).get("tipo") == "pc":
                state["pin"] = p


def main():
    global PC
    srv = ThreadingHTTPServer(("127.0.0.1", API_PORTA), Api)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        srv_ha = ThreadingHTTPServer(("0.0.0.0", HA_PORTA), ApiHA)
        threading.Thread(target=srv_ha.serve_forever, daemon=True).start()
        anuncia()
    except OSError as e:
        print(f"[ha] porta {HA_PORTA}: {e}", flush=True)
    try:
        import pc
        PC = pc.inicia(_ParaPC())
    except Exception as e:  # sem o conector do PC a caixinha segue igual
        print(f"[pc] {e!r}", flush=True)
    in_thread(bt_ligar, bt_ligado_salvo(), False)  # no boot volta como a pessoa deixou
    if not MQTT_HOST:
        print("[mqtt] sem servidor em /etc/caixinha/mqtt.env (configure no app Conexoes): seguindo sem MQTT", flush=True)
    elif os.environ.get("CAIXINHA_MQTT", "1") != "0":  # CAIXINHA_MQTT=0: testes sem mexer no HA
        client.connect_async(MQTT_HOST, MQTT_PORT, keepalive=30)
        client.loop_start()
    while True:
        try:
            refresh_all()
        except Exception as e:  # nunca derrubar o servico por um erro pontual
            print(f"[erro] {e}", flush=True)
        time.sleep(REFRESH_SECONDS)


if __name__ == "__main__":
    main()
