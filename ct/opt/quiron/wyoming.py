"""Fala Wyoming direto com o servidor de IA: audio vira texto (Whisper) e texto vira audio (Piper). So biblioteca padrao."""
import json
import socket
import time

import lugares


def _manda(s, tipo, dados=None, carga=b""):
    b = json.dumps(dados or {}, ensure_ascii=False).encode()
    s.sendall(json.dumps({"type": tipo, "version": "1.5.4", "data_length": len(b), "payload_length": len(carga)}).encode() + b"\n" + b + carga)


def _exato(f, n):
    b = f.read(n) if n else b""
    if len(b) != n:
        raise OSError("ligacao caiu no meio")
    return b


def _le(f):
    l = f.readline()
    if not l:
        raise OSError("o servico fechou a ligacao")
    h = json.loads(l)
    d = dict(h.get("data") or {})
    if h.get("data_length"):
        d.update(json.loads(_exato(f, h["data_length"])))
    return h["type"], d, _exato(f, h.get("payload_length") or 0)


def _liga(prazo):
    s = socket.create_connection(lugares.hub(), 2)
    s.settimeout(prazo)
    return s


def transcreve(pcm, rate=16000, direto=False, prazo=12):
    """PCM de 16 bits, um canal -> texto. direto=True pula o filtro de voz (quem fala)."""
    fmt = {"rate": rate, "width": 2, "channels": 1}
    with _liga(prazo) as s, s.makefile("rb") as f:
        _manda(s, "transcribe", {"language": "pt", **({"name": "direto"} if direto else {})})
        _manda(s, "audio-start", fmt)
        for i in range(0, len(pcm), 32000):
            _manda(s, "audio-chunk", fmt, pcm[i:i + 32000])
        _manda(s, "audio-stop")
        while True:
            t, d, _ = _le(f)
            if t == "transcript":
                return (d.get("text") or "").strip()
            if t == "error":
                raise OSError("o Whisper recusou")


def voz_escolhida():
    """A voz de Ajustes > Palavra e voz; vazio = a do servidor."""
    try:
        with open(lugares.DADOS + "/voz.json", encoding="utf8") as f:
            v = json.load(f).get("voz_resposta")
        return v if isinstance(v, str) else ""
    except (OSError, ValueError, AttributeError):
        return ""


def vozes():
    """[nomes das vozes em portugues do Brasil]"""
    with _liga(5) as s, s.makefile("rb") as f:
        _manda(s, "describe")
        while True:
            t, d, _ = _le(f)
            if t == "info":
                return [v["name"] for p in d.get("tts") or [] for v in p.get("voices") or [] if v.get("installed", True) and any(l.replace("-", "_").lower() == "pt_br" for l in v.get("languages") or [])]


def fala(texto, prazo=12, voz=None):
    """Texto -> (rate, pcm, segundos ate o primeiro som). Voz que sumiu do servidor nao deixa a caixinha muda: volta para a dele."""
    voz = voz_escolhida() if voz is None else voz
    try:
        return _fala(texto, prazo, voz)
    except (OSError, ValueError):
        if not voz:
            raise
        return _fala(texto, prazo, "")


def _fala(texto, prazo, voz):
    ini, primeiro, rate, som = time.monotonic(), None, 22050, []
    with _liga(prazo) as s, s.makefile("rb") as f:
        _manda(s, "synthesize", {"text": texto, **({"voice": {"name": voz}} if voz else {})})
        while True:
            t, d, c = _le(f)
            if t == "audio-start":
                rate = d.get("rate") or rate
            elif t == "audio-chunk":
                primeiro = primeiro or time.monotonic() - ini
                som.append(c)
            elif t == "audio-stop":
                return rate, b"".join(som), primeiro or time.monotonic() - ini
            elif t == "error":
                raise OSError("o Piper recusou")


def tem():
    """{"ouvir": bool, "falar": bool}"""
    try:
        with _liga(5) as s, s.makefile("rb") as f:
            _manda(s, "describe")
            while True:
                t, d, _ = _le(f)
                if t == "info":
                    return {"ouvir": bool(d.get("asr")), "falar": bool(d.get("tts"))}
    except (OSError, ValueError):
        return {"ouvir": False, "falar": False}
