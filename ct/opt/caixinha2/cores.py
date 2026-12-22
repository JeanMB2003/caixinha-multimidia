"""Cores e papel de parede do tema atual, em JSON (usa a mesma conta da interface GTK, num processo a parte)."""
import colorsys
import json
import sys

import gi
gi.require_version("Gtk", "4.0"); gi.require_version("Gdk", "4.0"); gi.require_version("GdkPixbuf", "2.0")
sys.path.insert(0, "/opt/multimidia")
import tema  # noqa: E402
from papel import azul, luz, mistura  # noqa: E402

tema._le()
c = tema.cor_hex


def veu(luz):   # o veu do modo descanso, na cor do tema
    h = tema.matiz()
    return "#%02x%02x%02x" % tuple(round(x * 255) for x in colorsys.hls_to_rgb((h or 0) / 360, luz, 0 if h is None else .45))


base = {
    "noturno": tema.noturno(), "claro": tema.claro(), "veu1": veu(.10), "veu2": veu(.08),
    "papel": tema.corte(tema.conf()["papel"], 1080, 1920) or azul.ARQ, "cartao": c("#0c2050"), "barra": c("#040d2b"),
    "painel": c("#0a1d58"), "realce": c("#6CCBFF"), "sobreRealce": c("#0A2A4D"), "kFundo": c("#042C53"),
    "kFaixa": c("#378ADD"), "kLuz": c("#E6F1FB"), "kRotulo": c("#85B7EB"), "kDita": c("#B5D4F4"), "horaNoturna": tema.no_horario_noturno()}
try:
    mix = json.load(open(tema.CONF)).get("mix")
except (OSError, ValueError):
    mix = None
if mix and not base["noturno"] and not tema.conf()["auto"]:   # combinacao escolhida: fundo de uma cor, destaque de outra
    base.update(mistura.tons(mix))
base["luzes"] = luz.grade(base["papel"])
print(json.dumps(base))
