"""O que o Frigate guardou: eventos de um dia, horas gravadas e os pedacos de video. So le; nada aqui mexe na tela."""
from datetime import datetime

from nucleo import frigate
from widgets.alertas import ICONE, NOMES

GRUPO = {"person": "pessoa", "face": "pessoa", "car": "carro", "truck": "carro", "bus": "carro", "license_plate": "carro", "dog": "bicho", "cat": "bicho", "bird": "bicho"}
DESENHO = {"pessoa": "person", "carro": "directions_car", "bicho": "pets"}


def _um(e):
    rot, d = e.get("label") or "", e.get("data") or {}
    g = GRUPO.get(rot, "outro")
    fim = e.get("end_time")
    return {"id": e["id"], "cam": e["camera"], "k": g, "nome": NOMES.get(rot, rot.replace("_", " ").capitalize()), "icone": DESENHO.get(g) or ICONE.get(rot, "two_wheeler" if rot == "motorcycle" else "visibility"),
            "t": e["start_time"], "f": fim or 0, "certeza": round(100 * (d.get("top_score") or d.get("score") or 0)), "zona": ", ".join(z.replace("_", " ").capitalize() for z in e.get("zones") or []),
            "clipe": bool(e.get("has_clip")), "foto": bool(e.get("has_snapshot")), "caixa": d.get("box") or [], "na": d.get("snapshot_frame_time") or 0}


def eventos(cam="", de=0, ate=0, limite=1000):
    r = frigate.api(f"/api/events?limit={limite}&include_thumbnails=0" + (f"&cameras={cam}" if cam else "") + (f"&after={de}" if de else "") + (f"&before={ate}" if ate else ""), 10)
    return [_um(e) for e in r] if isinstance(r, list) else None


def horas(cam, de):
    """Horas do dia que tem video: [[0, 1800], [1, 3600], ...] (hora, segundos)."""
    dia = datetime.fromtimestamp(de + 43200).strftime("%Y-%m-%d")
    r = frigate.api(f"/api/{cam}/recordings/summary?timezone={frigate.FUSO}", 10)
    r = r if isinstance(r, list) else []      # ligando, o Frigate responde uma mensagem no lugar da lista
    return next(([[int(h["hour"]), h.get("duration", 0)] for h in d.get("hours", [])] for d in r if d.get("day") == dia), [])


def pedacos(cam, de, ate):
    r = frigate.api(f"/api/{cam}/recordings?after={de}&before={ate}", 10)
    return None if not isinstance(r, list) else [[p["start_time"], p["end_time"]] for p in r]


def capacidades():
    """Por camera: grava? detecta? (as setas vem de Cameras.ptz)."""
    c = (frigate.api("/api/config", 8) or {}).get("cameras") or {}
    return {n: {"grava": bool((x.get("record") or {}).get("enabled")), "detecta": bool((x.get("detect") or {}).get("enabled")),
                "ptz": "pt" in (frigate.Cameras.ptz.get(n) or [])} for n, x in c.items()}
