"""Posicao da tela: em pe ou deitada, e de cabeca para baixo. O monitor da casa fica em pe com o desenho girado 270 (CX_GIRO)."""
import json
import os

from PySide6.QtGui import QGuiApplication

LADOS = {"pe": 0, "pe_inv": 180, "deitada": 90, "deitada_inv": 270}


def de(lado):
    return (int(os.environ.get("CX_GIRO", "270")) + LADOS.get(lado, 0)) % 360


def tamanho(giro, escalas=None, tela=None):
    """(largura, altura) em pontos, do jeito que a interface desenha. tela: a da Caixinha, se ja se sabe."""
    t = (tela or QGuiApplication.primaryScreen()).size()
    larga = t.width() > t.height()
    deitada = larga != (giro % 180 != 0)
    w, h = pontos((escalas or {}).get("deitada" if deitada else "pe", 100))
    return (w, h) if deitada else (h, w)


def pontos(pct):
    """Lado comprido e lado curto do desenho nesta escala: menor a escala, mais coisa cabe. A mesma conta esta no Main.qml."""
    w = round(1280 * 100 / max(60, min(130, int(pct))) / 32) * 32
    return w, w * 9 // 16


def guarda(arq, w, h, giro):
    """Para o tela_pc.py (o app do Windows ve e controla a tela)."""
    with open(arq, "w") as f:
        json.dump({"w": w, "h": h, "giro": giro}, f)
