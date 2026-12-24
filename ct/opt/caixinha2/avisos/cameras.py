"""Avisos do Frigate (MQTT frigate/events) e de outros programas da casa (topico caixinha/notificar).
Pessoa passa pelo Nao perturbe; bicho so fica guardado; a mesma camera atualiza o aviso dela em vez de empilhar."""
import json
import os
import threading
import time

from acoes.midia import manda
from gravacoes import dados
from nucleo import frigate
from widgets.alertas import ICONE, NOMES, TIPO

MQTT_ENV = "/etc/caixinha/mqtt.env"
CHAVE = {"person": "notif_pessoa", "face": "notif_pessoa", "car": "notif_carro", "truck": "notif_carro", "bus": "notif_carro", "motorcycle": "notif_moto"}
BICHOS = ("dog", "cat", "bird")


def _env():
    out = {}
    try:
        for li in open(MQTT_ENV, encoding="utf8"):
            k, _, v = li.strip().partition("=")
            if k and not k.startswith("#"):
                out[k.strip()] = v.strip().strip('"').strip("'")
    except OSError:
        pass
    return out


class Cameras:
    def __init__(self, cx, avisos, prefs):
        self.cx, self.av, self.prefs, self.ultimas = cx, avisos, prefs, {}
        threading.Thread(target=self._laco, daemon=True).start()

    def _laco(self):
        import paho.mqtt.client as mqtt
        while not (e := _env()).get("MQTT_HOST"):     # ainda sem MQTT em Ajustes > Conexoes
            time.sleep(30)
        c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="caixinha-2-avisos" + (f"-{os.getpid()}" if os.environ.get("CX_VAR") else ""))      # a copia de teste nao pode derrubar a de verdade
        if e.get("MQTT_USER"):
            c.username_pw_set(e["MQTT_USER"], e.get("MQTT_PASS"))
        c.on_connect = lambda c, *_: c.subscribe([("frigate/events", 0), ("caixinha/notificar", 0)])
        c.on_message = self._msg
        c.connect_async(e["MQTT_HOST"], int(e.get("MQTT_PORT") or "1883"), keepalive=30)
        c.loop_forever(retry_first_connection=True)

    def _msg(self, _c, _u, m):
        try:
            if m.topic == "caixinha/notificar":
                if not m.retain:
                    self._casa(m.payload.decode("utf8", "ignore").strip())
                return
            j = json.loads(m.payload)
            if j.get("type") in ("new", "end"):
                cam = (j.get("after") or {}).get("camera", "")
                self.cx._na_tela.emit(lambda: self.cx.grav.novidade.emit(cam))
            if j.get("type") == "end":
                self.cx._na_tela.emit(lambda: self.acabou(j.get("after") or {}))
            if j.get("type") == "new":
                self.cx._na_tela.emit(lambda: self.viu(j.get("after") or {}))
        except Exception as e:
            print("avisos:", type(e).__name__, e, flush=True)

    def _casa(self, txt):
        if not txt or not self.prefs.p["notif_ha"]:
            return
        try:
            j = json.loads(txt)
            t, x = str(j.get("titulo") or j.get("title") or ""), str(j.get("texto") or j.get("message") or "")
        except (ValueError, AttributeError):
            t, x = txt, ""
        t, x = (t or x)[:90], x[:240] if t else ""
        self.cx._na_tela.emit(lambda: self.av.poe({"id": f"casa:{t}", "grupo": "casa", "titulo": t, "texto": x or "Casa"}))

    def testa(self, cam):
        """Aviso de mentira so nesta tela (a telinha e o Home Assistant nao ficam sabendo). cam: id, ou vazio para a primeira."""
        c = next((c for c in self.cx._cams if not cam or c["id"] == cam), None)
        if not c:
            return "nao achei essa camera"
        def poe(l):       # tocar no aviso de teste leva ao ultimo evento dela, como num de verdade
            e = (l or [{}])[0]
            self.av.poe({"id": "cam:" + c["id"], "grupo": "cam", "titulo": f"Teste · {c['nome']}", "texto": "Câmera ao vivo", "cam": c["id"], "evento": e.get("id", ""), "inicio": e.get("t", 0),
                         "img": frigate.url(f"/api/events/{e.get('id', 'teste')}/thumbnail.jpg"), "segundos": int(self.prefs.p["notif_segundos"])})
        self.cx.grav._fora(lambda: dados.eventos(c["id"], limite=1), poe)

    def acabou(self, a):
        """O que a camera viu foi embora: o aviso ganha a repeticao."""
        v = self.av.acha("cam:" + a.get("camera", ""))
        if v and v["evento"] and v["evento"] == a.get("id") and a.get("end_time"):
            self.av.atualiza(v["id"], fim=a["end_time"])

    def viu(self, a):
        """Uma deteccao: a = {label, camera, id}."""
        lab, cam, p = a.get("label", ""), a.get("camera", ""), self.prefs.p
        if not p[CHAVE.get(lab, "notif_outros")] and lab not in BICHOS or not cam:
            return
        k = (lab, cam)
        if p["notif_repete"] and time.time() - self.ultimas.get(k, 0) < 90:
            return
        self.ultimas[k] = time.time()
        pessoa, nome = TIPO.get(lab) == "pessoa", NOMES.get(lab, lab.replace("_", " ").capitalize())
        mostra = not self.av.muda(cam) and not (lab in BICHOS and not p["notif_outros"])
        local = frigate.Cameras.nome(cam)
        if mostra and not (self.prefs.calado and not (pessoa and p["dnd_cam_urgente"])):
            manda("camera_aviso", {"cam": cam, "texto": f"{nome} na câmera {local}", "icone": ICONE.get(TIPO.get(lab)) or ICONE.get(lab, "visibility")})   # telinha
        self.av.poe({"id": "cam:" + cam, "grupo": "cam", "titulo": f"{nome} · {local}", "texto": "Câmera ao vivo", "cam": cam, "evento": a.get("id", ""), "inicio": a.get("start_time") or time.time(), "pessoa": pessoa,
                     "icone": ICONE.get(TIPO.get(lab)) or ICONE.get(lab, "visibility"), "img": frigate.url(f"/api/events/{a.get('id', '')}/thumbnail.jpg"),
                     "segundos": int(p["notif_segundos"])}, mostra, pessoa)
