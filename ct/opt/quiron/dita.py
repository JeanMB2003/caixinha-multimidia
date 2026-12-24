#!/usr/bin/env python3
"""Falar para o campo do app Quiron: ouve o microfone e escreve o que a pessoa diz. So escreve: nao entende, nao responde e nao aciona nada.
O servico (servico.py) abre este programa quando a pessoa toca no microfone, com o Python do programa de voz, que tem o filtro de eco e o de voz.
Sai uma linha de JSON por vez: {"texto"} enquanto ela fala e, no fim, {"fim": texto, "porque": "" | "nada" | "confuso" | "mic" | "ia"}. Uma linha na entrada = a pessoa mandou parar."""
import json
import os
import queue
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.append("/opt/voz")
import wyoming  # noqa: E402
from encerra import repete_dicas  # noqa: E402
from fim_de_fala import FimDeFala  # noqa: E402
from texto import palavras  # noqa: E402

BLOCO, TRECHO, TRECHOS = 1024, 3, 7      # sem pausa, escreve a cada 3 s; no maximo 7 rascunhos
CALMA = 70                               # quem dita pensa no meio: para com 1,5 s de silencio, e nao 0,8
SEM_SOM = 3


def microfone(fila):
    """Poe na fila o som do microfone, sem o que a propria caixa esta tocando."""
    os.environ.setdefault("VOZ_ECO_REF", "caixinha_local.monitor"); os.environ.setdefault("VOZ_GANHO_DB", "12")      # iguais aos do programa de voz
    try:
        import soundcard
        from eco import Eco
        eco = Eco(BLOCO)
        with soundcard.get_microphone(os.environ.get("QUIRON_MIC", "caixinha_mic")).recorder(samplerate=16000, channels=1, blocksize=BLOCO) as r:
            while True:
                fila.put(eco(r.record(BLOCO).reshape(-1))[1])
    except Exception as e:
        print("microfone", type(e).__name__, file=sys.stderr, flush=True)
        fila.put(None)


def limpo(t):
    return "" if repete_dicas(t) or not palavras(t) else " ".join(t.split())


def escuta(fila, parar, diz, transcreve=wyoming.transcreve, fim=None):
    """fila: pedacos de PCM (None = o microfone caiu). parar: Event. diz(dict): conta para o servico."""
    fim = fim or FimDeFala(); fim.mais = CALMA
    rascunho, ate, quantos, vozes, texto = None, 0, 0, -99, [None]

    def escreve(pcm):
        try:
            texto[0] = limpo(transcreve(pcm))
            if texto[0]:
                diz({"texto": texto[0]})
        except (OSError, ValueError):
            texto[0] = None
    porque, som = "", time.monotonic()
    while not parar.is_set():
        try:
            b = fila.get(timeout=.2)
        except queue.Empty:
            if time.monotonic() - som < SEM_SOM:
                continue
            b = None
        if b is None:
            porque = "mic"; break
        som = time.monotonic(); o = fim.ouve(b)
        if o in ("acabou", "nada"):
            break
        if quantos < TRECHOS and (rascunho is None or not rascunho.is_alive()) and (o == "pausa" or fim.comecou and fim.n - max(ate, fim.ini) > TRECHO * 100):
            quantos += 1; ate, vozes = fim.n, fim.vozes
            rascunho = threading.Thread(target=escreve, args=(fim.audio(),), daemon=True); rascunho.start()
    if not fim.comecou:
        return diz({"fim": "", "porque": porque or "nada"})
    diz({"entendendo": True})
    if rascunho:
        rascunho.join(15)
    if not rascunho or fim.vozes - vozes > 5 or texto[0] is None:      # falou mais depois do rascunho
        try:
            texto[0] = limpo(transcreve(fim.audio()))
        except (OSError, ValueError):
            return diz({"fim": texto[0] or "", "porque": "ia"})
    diz({"fim": texto[0], "porque": "" if texto[0] else "confuso"})


def main():
    fila, parar = queue.Queue(), threading.Event()

    def entrada():
        sys.stdin.readline(); parar.set()
    for f in (entrada, lambda: microfone(fila)):
        threading.Thread(target=f, daemon=True).start()
    escuta(fila, parar, lambda d: print(json.dumps(d, ensure_ascii=False), flush=True))
    os._exit(0)


if __name__ == "__main__":
    main()
