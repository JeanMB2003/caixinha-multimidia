"""O que a camera acabou de ver, na hora: o Frigate conta por MQTT (frigate/events) e a pagina mostra um recado com a foto.

As regras sao as da caixinha (caixinha2/avisos/cameras.py), com os mesmos ajustes: o que avisar, Nao perturbe, e a mesma coisa na mesma camera uma vez a cada 90 s.
"""
import json
import time

from cameras_web import IDENT, evento
from cores import json_de

PADRAO = {"notif_pessoa": True, "notif_carro": True, "notif_moto": True, "notif_outros": False, "notif_segundos": 12, "notif_repete": True,
          "dnd_agora": False, "dnd_prog": False, "dnd_ini": 23, "dnd_fim": 7, "dnd_dias": [0, 1, 2, 3, 4, 5, 6], "dnd_cam_urgente": True}
CHAVE = {"person": "notif_pessoa", "face": "notif_pessoa", "car": "notif_carro", "truck": "notif_carro", "bus": "notif_carro", "motorcycle": "notif_moto"}
MESMA, ABERTO, RECENTE = 60, 180, 60      # segundos, como no app do Windows (regras.js): o Frigate perde a pessoa e acha de novo com outro numero, e ainda e a mesma visita
VALE = 45      # segundos: quem abre a pagina depois disso ja nao recebe o recado


def calado(p, t=None):
    """O Nao perturbe da caixinha. A faixa que passa da meia-noite conta pelo dia em que comecou."""
    if p["dnd_agora"]:
        return True
    if not p["dnd_prog"]:
        return False
    t, ini, fim = t or time.localtime(), int(p["dnd_ini"]), int(p["dnd_fim"])
    dia = t.tm_wday if t.tm_hour >= ini or ini <= fim else (t.tm_wday - 1) % 7
    return dia in p["dnd_dias"] and ini != fim and (t.tm_hour >= ini or t.tm_hour < fim if ini > fim else ini <= t.tm_hour < fim)


class Avisos:
    def __init__(self, chegou):
        self.chegou, self.ultimas, self.visitas, self.l = chegou, {}, {}, []      # chegou(): ha evento novo, a lista de alertas pode ler de novo

    def _continua(self, a, acabou):
        """Anota que ele esta ali; diz se ja estava antes desta mensagem."""
        agora, v = time.monotonic(), self.visitas.setdefault((a.get("label"), a["camera"]), {"t": -999, "abertos": set()})
        antes = agora - v["t"] < (ABERTO if v["abertos"] else MESMA)
        if not antes:
            v["abertos"].clear()
        (v["abertos"].discard if acabou else v["abertos"].add)(a["id"])
        v["t"] = agora
        return antes

    def viu(self, payload):
        """Uma mensagem de frigate/events. Devolve o aviso, se virou um."""
        try:
            j = json.loads(payload)
            a = j.get("after") or {}
            if j.get("type") not in ("new", "update", "end") or not a.get("camera") or not IDENT.fullmatch(str(a.get("id"))):
                return None
            if a.get("stationary") and j["type"] != "end":      # carro estacionado nao segura o aviso de outro que chega
                return None
            antes = self._continua(a, j["type"] == "end")
            if j["type"] != "new" or a.get("false_positive") or time.time() - float(a.get("start_time") or 0) > RECENTE:
                return None
            e, rot = evento({**a, "start_time": float(a.get("start_time") or time.time()), "end_time": None}), a.get("label") or ""
        except (ValueError, TypeError, KeyError, AttributeError):
            return None
        self.chegou()
        p, agora = {**PADRAO, **json_de("ajustes.json", {})}, time.monotonic()
        if not p[CHAVE.get(rot, "notif_outros")] or calado(p) and not (e["k"] == "pessoa" and p["dnd_cam_urgente"]):
            return None
        if p["notif_repete"] and (antes or agora - self.ultimas.get((rot, e["cam"]), -999) < 90):
            return None
        self.ultimas[(rot, e["cam"])] = agora
        v = {k: e[k] for k in ("id", "cam", "local", "nome", "icone", "k")} | {"hora": time.strftime("%H:%M"), "segundos": max(5, min(60, int(p["notif_segundos"]))), "em": agora}
        self.l = [x for x in self.l if agora - x["em"] < VALE][-4:] + [v]
        return v

    def lista(self):
        agora = time.monotonic()
        return [{**x, "em": round(agora - x["em"])} for x in self.l if agora - x["em"] < VALE]
