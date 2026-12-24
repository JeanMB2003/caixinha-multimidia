"""Cameras pelo Frigate: lista, eventos de um dia, horas gravadas, videos e setas. So devolve dados prontos ou enderecos internos; o navegador nunca ve o endereco.

Os mesmos grupos e a mesma leitura de caixinha2/gravacoes/dados.py, que nao da para usar aqui porque depende da tela.
"""
import json
import re
import threading
import time
import urllib.parse
from datetime import datetime, timedelta

FUSO = "America/Sao_Paulo"
ROTULOS = {"person": ("Pessoa", "person"), "face": ("Rosto", "person"), "car": ("Carro", "directions_car"), "license_plate": ("Placa", "directions_car"),
           "motorcycle": ("Moto", "two_wheeler"), "bicycle": ("Bicicleta", "pedal_bike"), "bus": ("Ônibus", "directions_bus"), "truck": ("Caminhão", "local_shipping"),
           "dog": ("Cachorro", "pets"), "cat": ("Gato", "pets"), "bird": ("Pássaro", "pets"), "package": ("Pacote", "inventory_2")}
GRUPOS = {"pessoa": ("person", "face"), "carro": ("car", "truck", "bus", "license_plate"), "bicho": ("dog", "cat", "bird")}
GRUPO = {r: g for g, l in GRUPOS.items() for r in l}
MEXE = {"cima": "MOVE_UP", "baixo": "MOVE_DOWN", "esquerda": "MOVE_LEFT", "direita": "MOVE_RIGHT", "perto": "ZOOM_IN", "longe": "ZOOM_OUT"}
IDENT = re.compile(r"\d{9,11}(\.\d{1,9})?-[a-z0-9]{1,20}")
VER, BAIXAR = 130, 1800      # segundos de video por pedido: para assistir e para baixar


def bonito(t):
    return t.replace("_", " ").title()


def evento(e):
    rot, d, ini, fim = e.get("label") or "", e.get("data") or {}, e["start_time"], e.get("end_time")
    nome, ic = ROTULOS.get(rot, (rot.replace("_", " ").capitalize() or "Algo", "visibility"))
    return {"id": e["id"], "cam": e["camera"], "local": bonito(e["camera"]), "k": GRUPO.get(rot, "outro"), "nome": nome, "icone": ic, "t": round(ini, 1), "f": round(fim, 1) if fim else 0,
            "certeza": round(100 * (d.get("top_score") or d.get("score") or 0)), "zona": ", ".join(z.replace("_", " ").capitalize() for z in e.get("zones") or []), "clipe": bool(e.get("has_clip"))}


class Frigate:
    """base(): endereco do Frigate; pede(url): le JSON; publica(topico, valor): MQTT, True se saiu."""

    def __init__(self, base, pede, publica):
        self.base, self.pede, self.publica = base, pede, publica
        self.ptz, self.lidas, self.indo, self.freio, self.trava = {}, [], {}, {}, threading.Lock()

    # ---- ler
    def lista(self):
        if not self.base():
            return []
        out = []
        for n, c in (self.pede(self.base() + "/api/config").get("cameras") or {}).items():
            if not c.get("enabled", True):
                continue
            if n not in self.ptz:      # a camera responde uma vez so; se nao respondeu, tenta na proxima leitura
                try:
                    self.ptz[n] = (self.pede(f"{self.base()}/api/{urllib.parse.quote(n)}/ptz/info") or {}).get("features") or []
                except (OSError, ValueError):
                    pass
            f = self.ptz.get(n, [])
            out.append({"id": n, "nome": bonito(n), "grava": bool((c.get("record") or {}).get("enabled")), "detecta": bool((c.get("detect") or {}).get("enabled")), "gira": "pt" in f, "zoom": "zoom" in f})
        self.lidas = out
        return out

    def tem(self, cam):
        return next((c for c in self.lidas if c["id"] == cam), None)

    def alertas(self):
        if not self.base():
            return []
        hoje, out = datetime.now().date(), []
        for e in map(evento, self.pede(self.base() + "/api/events?limit=50&include_thumbnails=0")):
            ini, fim = datetime.fromtimestamp(e["t"]), e["f"]
            out.append({**{k: e[k] for k in ("id", "cam", "local", "nome", "icone", "t", "f", "k", "zona", "certeza")}, "hoje": ini.date() == hoje, "hora": ini.strftime("%H:%M" if ini.date() == hoje else "%d/%m %H:%M"),
                        "dura": f"{max(1, round(fim - e['t']))} s" if fim else "agora", "agora": not fim and time.time() - e["t"] < 600, "clipe": e["clipe"] and bool(fim)})
        return out

    def dia(self, cam, dia):
        """Tudo de uma camera num dia ("2026-12-23"): eventos, do mais novo ao mais velho, e os segundos gravados em cada hora."""
        de = datetime.strptime(dia, "%Y-%m-%d")
        ini, fim, c = de.timestamp(), (de + timedelta(days=1)).timestamp(), urllib.parse.quote(cam)
        ev = self.pede(f"{self.base()}/api/events?limit=1000&include_thumbnails=0&cameras={c}&after={ini:.0f}&before={fim:.0f}")
        r = self.pede(f"{self.base()}/api/{c}/recordings/summary?timezone={FUSO}")
        horas = next((d.get("hours") or [] for d in (r if isinstance(r, list) else []) if d.get("day") == dia), [])
        return {"de": ini, "ate": fim, "ev": [evento(e) for e in ev], "horas": sorted([int(h["hour"]), round(h.get("duration") or 0)] for h in horas)}

    def eventos(self, antes, tipo):
        """Uma leva de todas as cameras, mais velhos que "antes". ate = de onde pedir a proxima (0: acabou)."""
        n = 200 if tipo == "outro" else 60
        filtro = "&labels=" + ",".join(GRUPOS[tipo]) if tipo in GRUPOS else ""
        l = [evento(e) for e in self.pede(f"{self.base()}/api/events?limit={n}&include_thumbnails=0&before={antes:.3f}{filtro}")]
        return {"ev": [e for e in l if tipo in ("", e["k"])], "ate": l[-1]["t"] if len(l) == n else 0}

    # ---- enderecos internos (ou None): camera so da lista, evento so com cara de evento
    def foto(self, cam, alt):
        if self.tem(cam):
            return f"{self.base()}/api/{urllib.parse.quote(cam)}/latest.jpg?h={max(120, min(1080, alt))}"

    def momento(self, cam, t):
        if self.tem(cam) and 0 < t < time.time():
            return f"{self.base()}/api/{urllib.parse.quote(cam)}/recordings/{t:.1f}/snapshot.png"

    def trecho(self, cam, de, ate, baixar=False):
        ate = min(ate, time.time())
        if self.tem(cam) and 0 < de < ate and ate - de <= (BAIXAR if baixar else VER):
            return f"{self.base()}/api/{urllib.parse.quote(cam)}/start/{de:.0f}/end/{ate:.0f}/clip.mp4"

    def do_evento(self, ident, clipe):
        if self.base() and IDENT.fullmatch(ident):
            return f"{self.base()}/api/events/{ident}/" + ("clip.mp4" if clipe else "thumbnail.jpg")

    # ---- setas: a camera anda ate alguem mandar parar. Se o navegador sumir no meio, para sozinha
    def gira(self, cam, para):
        c = self.tem(cam)
        if not c or para not in (*MEXE, "para") or (para in ("perto", "longe") and not c["zoom"]) or (para in ("cima", "baixo", "esquerda", "direita") and not c["gira"]):
            return 400, "Essa câmera não faz isso"
        with self.trava:
            t = self.freio.pop(cam, None)
            if t:
                t.cancel()
            if para == "para":
                foi = cam not in self.indo or self.publica(f"frigate/{cam}/ptz", "STOP")
                self.indo.pop(cam, None)
            else:
                foi = self.indo.get(cam) == para or self.publica(f"frigate/{cam}/ptz", MEXE[para])
                if foi:
                    self.indo[cam] = para
                    t = self.freio[cam] = threading.Timer(1.5, self.gira, (cam, "para"))
                    t.daemon = True
                    t.start()
        return None if foi else (409, "Sem contato com a câmera")
