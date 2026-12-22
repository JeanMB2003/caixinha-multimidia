"""Deteccoes do Frigate: ultimos eventos, com foto e clipe."""
import time
from datetime import datetime

from nucleo import frigate

NOMES = {"person": "Pessoa", "car": "Carro", "dog": "Cachorro", "cat": "Gato", "motorcycle": "Moto", "bicycle": "Bicicleta",
         "bus": "Ônibus", "truck": "Caminhão", "bird": "Pássaro", "package": "Pacote", "face": "Rosto", "license_plate": "Placa"}
TIPO = {"person": "pessoa", "face": "pessoa", "car": "carro", "motorcycle": "carro", "bus": "carro", "truck": "carro", "license_plate": "carro"}
ICONE = {"pessoa": "person", "carro": "directions_car", "dog": "pets", "cat": "pets", "bicycle": "pedal_bike"}


def le():
    r = frigate.api("/api/events?limit=50&include_thumbnails=0", 6)
    if r is None:
        return None
    hoje, out = datetime.now().date(), []
    for e in r:
        ini, fim, rot = datetime.fromtimestamp(e["start_time"]), e.get("end_time"), e.get("label") or ""
        tipo = TIPO.get(rot, "outro")
        out.append({"id": e["id"], "cam": e["camera"], "local": frigate.Cameras.nome(e["camera"]), "nome": NOMES.get(rot, rot.replace("_", " ").capitalize()),
                    "tipo": tipo, "icone": ICONE.get(tipo) or ICONE.get(rot, "visibility"), "hoje": ini.date() == hoje,
                    "hora": ini.strftime("%H:%M" if ini.date() == hoje else "%d/%m %H:%M"),
                    "dura": f"{max(1, round(fim - e['start_time']))} s" if fim else "agora",
                    "agora": not fim and time.time() - e["start_time"] < 600,
                    "foto": frigate.url(f"/api/events/{e['id']}/thumbnail.jpg"),
                    "clipe": frigate.url(f"/api/events/{e['id']}/clip.mp4") if e.get("has_clip") else ""})
    return out
