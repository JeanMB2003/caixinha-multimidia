"""
Notificacoes na tela da caixinha: deteccoes do Frigate (MQTT frigate/events) e avisos do Home Assistant (uma
automacao publica um texto no topico caixinha/notificar). Respeitam Ajustes > Notificacoes e o Nao perturbe.
"""
import json
import threading
import time

from gi.repository import GLib

import ajustes_ui

MQTT_ENV = "/etc/caixinha/mqtt.env"
NOMES = {"person": ("Pessoa", "person"), "car": ("Carro", "directions_car"), "dog": ("Cachorro", "pets"),
         "cat": ("Gato", "pets"), "motorcycle": ("Moto", "two_wheeler"), "bicycle": ("Bicicleta", "pedal_bike")}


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


class Notificacoes:
    def __init__(self, c):
        self.c = c
        self.ultimas = {}
        threading.Thread(target=self._laco, daemon=True).start()

    def _laco(self):
        try:
            import paho.mqtt.client as mqtt
        except ImportError:
            return
        while not (e := _le_env(MQTT_ENV)).get("MQTT_HOST"):  # ainda sem MQTT no app Conexoes
            time.sleep(30)
        cl = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="caixinha-central-notif")
        if e.get("MQTT_USER"):
            cl.username_pw_set(e["MQTT_USER"], e.get("MQTT_PASS"))
        cl.on_connect = lambda c, *_: (c.subscribe("frigate/events"), c.subscribe("caixinha/notificar"))
        cl.on_message = self._msg
        cl.connect_async(e["MQTT_HOST"], int(e.get("MQTT_PORT") or "1883"), keepalive=30)
        cl.loop_forever(retry_first_connection=True)

    def _calado(self, urgente=False):
        p = ajustes_ui.prefs()
        return p["dnd_silenciar"] and ajustes_ui.dnd_ativo() and not (urgente and p["dnd_cam_urgente"])

    def _msg(self, _c, _u, m):
        try:
            if m.topic == "caixinha/notificar":
                if not ajustes_ui.prefs()["notif_ha"] or self._calado():
                    return
                txt = m.payload.decode("utf8", "ignore").strip()
                try:
                    j = json.loads(txt)
                    txt = " · ".join(x for x in (j.get("titulo"), j.get("texto") or j.get("message")) if x)
                except ValueError:
                    pass
                if txt:
                    GLib.idle_add(self.c._aviso, txt[:90], 6, "notifications")
                return
            j = json.loads(m.payload)
            if j.get("type") != "new":
                return
            a = j.get("after") or {}
            lab, cam = a.get("label", ""), a.get("camera", "")
            pessoa = lab == "person"
            p = ajustes_ui.prefs()
            chave = {"person": "notif_pessoa", "car": "notif_carro", "motorcycle": "notif_moto"}.get(lab, "notif_outros")
            if not p[chave] or self._calado(pessoa):
                return
            k = (lab, cam)
            if time.time() - self.ultimas.get(k, 0) < 90:  # a mesma coisa na mesma camera: um aviso so
                return
            self.ultimas[k] = time.time()
            nome, ic = NOMES.get(lab, (lab.capitalize(), "visibility"))
            GLib.idle_add(self.c.alerta_camera, cam, f"{nome} na câmera {cam.replace('_', ' ').capitalize()}", ic)
        except Exception as e:
            print("notificacoes:", e, flush=True)
