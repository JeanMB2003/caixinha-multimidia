"""Que tipo de aparelho e: pela categoria da Tuya e, na falta, pelo catalogo do Tuya Local (gera_catalogo.py)."""
import json
import os

CATEGORIA = {"kg": "int", "tgkg": "int", "tdq": "int", "cjkg": "int", "dj": "lam", "dd": "lam", "xdd": "lam", "fwd": "lam", "dc": "lam", "tgq": "lam", "tyndj": "lam", "gyd": "lam", "cz": "tom", "pc": "tom", "wkcz": "tom",
             "cl": "cor", "clkg": "cor", "sp": "cam"}
try:
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "catalogo.json"), encoding="utf8") as _f:
        MODELOS = json.load(_f)
except (OSError, ValueError):
    MODELOS = {}


def tipo(produto, categoria=""):
    return CATEGORIA.get(categoria) or (MODELOS.get(produto) or ["out"])[0]
