"""As cameras por fora (voz, Home Assistant, PC): "camera garagem", "camera_mexe esquerda", "camera_foto", "camera_grava", "camera_hora 14:30", "camera_evento anterior",
"pip garagem", "pip sair", "pip_tamanho grande". Sem nome, vale a camera que esta escolhida."""
import re

from acoes.lista import limpa
from gravacoes.central import MEXE

TAM = {"pequena": "p", "pequeno": "p", "media": "m", "medio": "m", "grande": "g"}


def mapa(cx, gr, prefs):
    def qual(v):
        v = limpa(v)
        return next((c["id"] for c in cx._cams if v and (v == limpa(c["id"]) or v in limpa(c["nome"]) or limpa(c["nome"]) in v)), "")

    def camera(v):
        if v and not qual(v):
            return "nao achei essa camera"
        gr.pede.emit("camera", qual(v))

    def pip(v):
        if limpa(v) in ("sair", "fechar", "off"):
            return gr.pede.emit("pip", "-")
        if v and not qual(v):
            return "nao achei essa camera"
        gr.pede.emit("pip", qual(v))

    def mexe(v):
        para = next((k for k in MEXE if k in limpa(v)), "")
        if not para:
            return "opcoes: " + ", ".join(MEXE)
        cam = qual(limpa(v).replace(para, "").strip()) or next((c for c, x in gr._cap.items() if x["ptz"]), "")
        if not cam:
            return "nenhuma camera que mexe"
        gr.mexe_um_pouco(cam, para)

    def hora(v):
        m = re.search(r"(\d{1,2})(?::|h| e )?(\d{2})?", limpa(v))
        if not m or int(m.group(1)) > 23 or int(m.group(2) or 0) > 59:
            return "diga a hora, como 14:30"
        gr.pede.emit("hora", f"{int(m.group(1))}:{int(m.group(2) or 0)}")

    def evento(v):
        if limpa(v) not in ("ultimo", "anterior", "proximo", ""):
            return "opcoes: ultimo, anterior, proximo"
        gr.pede.emit("evento", limpa(v) or "ultimo")

    def tamanho(v):
        if limpa(v) not in TAM:
            return "opcoes: pequena, media, grande"
        prefs.poe(pip_larg={"p": 340, "m": 440, "g": 580}[TAM[limpa(v)]])
    return {"camera": camera, "pip": pip, "camera_mexe": mexe, "camera_hora": hora, "camera_evento": evento, "pip_tamanho": tamanho,
            "camera_foto": lambda v: gr.pede.emit("foto", qual(v)), "camera_grava": lambda v: gr.pede.emit("grava", qual(v))}
