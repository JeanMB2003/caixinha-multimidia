"""Arquivos, video e musica por fora: "arquivos downloads", "arquivos busca contrato", "lixeira", "esvazia_lixeira" (pergunta na tela),
"video nome", "video_faz pausar|tocar|+10|-10", "toca_arquivo nome", "poe_no_inicio lixeira",
"fotos", "fotos passar" (uma atras da outra), "foto_info" (com uma foto aberta)."""
import os

from acoes.lista import limpa
from arquivos import disco

LUGARES = {"downloads": "baixados", "baixados": "baixados", "imagens": "imagens", "fotos": "imagens", "videos": "videos", "musicas": "musicas", "documentos": "documentos",
           "lixeira": "lixeira", "armazenamento": "armazem", "favoritos": "fixos", "memoria": "memoria", "grandes": "grandes", "repetidos": "repetidos", "ftp": "rede", "rede": "rede", "": "inicio", "inicio": "inicio"}


def mapa(cx, arq, vid, ms):
    abre = lambda i: cx.acoes.tela.emit("abrir", i)

    def arquivos(v):
        q = limpa(v)
        l = "busca:" + str(v).strip()[6:].strip() if q.startswith("busca ") else LUGARES.get(q)
        if not l:
            return "lugares: " + ", ".join(k for k in LUGARES if k) + ", busca <nome>"
        if l == "lixeira":
            return abre("lixeira")
        arq.vai(l)
        abre("arquivos")

    def fotos(v):
        abre("fotos")
        if limpa(v).startswith("pass"):
            cx.ft.pedePasseio.emit()

    def video(v):
        q = limpa(v).split()
        if not q:
            return abre("video")
        p = next((p for p, _s in disco.anda() if disco.tipo(p) == "vid" and all(x in limpa(os.path.basename(p)) for x in q)), None)
        if not p:
            return "nao achei esse video na caixinha"
        arq.pedeVideo.emit(p)

    def video_faz(v):
        if limpa(v) not in ("tocar", "pausar", "alterna", "+10", "-10"):
            return "opcoes: tocar, pausar, alterna, +10, -10"
        vid.pede.emit(limpa(v))

    def poe(v):
        i = limpa(v)
        if i not in {a["id"] for a in cx._apps}:
            return "nao conheco esse app"
        cx.acoes.tela.emit("poe_no_inicio", i)
    return {"arquivos": arquivos, "lixeira": lambda v: abre("lixeira"), "esvazia_lixeira": lambda v: cx.acoes.tela.emit("esvazia_lixeira", ""),
            "fotos": fotos, "foto_info": lambda v: cx.ft.pedeInfo.emit(), "video": video, "video_faz": video_faz, "toca_arquivo": lambda v: ms.tocaNome(str(v)), "poe_no_inicio": poe}
