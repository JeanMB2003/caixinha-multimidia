"""O som pelo cabo do monitor (HDMI ou DisplayPort). Monitor que aceita som vira uma saida; ao ser tirado, a saida some e o
PipeWire devolve o som para a de antes sozinho. Ele so aparece na lista: quem escolhe e a pessoa.

A placa diz o que ha em cada saida no "ELD", que o driver do kernel preenche do mesmo jeito em NVIDIA, Intel e AMD. Por isso
nada aqui depende da marca. O conteiner precisa ter /dev/snd/controlCx e pcmCxDyp da placa; sem eles, nada muda.
"""
import glob
import json
import os
import re
import subprocess
import threading
import time

PREFIXO = "caixinha_hdmi_"
PROC, DEV = os.environ.get("CX_SOM_PROC", "/proc/asound"), os.environ.get("CX_SOM_DEV", "/dev/snd")
APAGADOS = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/run/som"), "monitores-apagados.json")      # desligados no botao: quem ve e a interface
VISTOS = os.path.expanduser("~/.local/state/caixinha-monitores-som.json")
PRIMEIRO = 30        # volume na primeira vez de cada monitor. Depois o WirePlumber lembra o de cada saida pelo nome
_trava, _guarda = threading.Lock(), {"selo": None, "quer": {}, "falta": 0, "falhou": None}


def _roda(*c):
    r = subprocess.run(c, capture_output=True, text=True, timeout=8)
    return r.returncode, r.stdout


def _limpa(n):
    return re.sub(r"[^\w .+-]", "", n).strip()


def nome_eld(b):
    """Nome do monitor nos bytes do ELD ('' se ele nao aceita som ou nao diz)."""
    if len(b) < 20 or not b[5] >> 4:        # byte 5, parte alta: quantos formatos de som ele aceita
        return ""
    return _limpa(bytes(b[20:20 + (b[4] & 31)]).decode("ascii", "ignore")) or "Monitor"


def _elds(placa):
    """{numero do pcm: bytes}, pelos controles da placa."""
    cod, t = _roda("amixer", "-c", str(placa), "contents")
    if cod:
        return None
    return {int(d): [int(x, 16) for x in re.findall(r"0x[0-9a-f]{2}", v)] for d, v in re.findall(r"name='ELD'(?:,index=\d+)?,device=(\d+)\n[^\n]*\n  : values=([^\n]*)", t)}


def ligados():
    """{nome da saida: (descricao, "hw:x,y")} do que esta ligado agora, ou None se nao deu para saber."""
    try:
        fora = [_limpa(n) for n in json.load(open(APAGADOS))]
    except (OSError, ValueError):
        fora = []
    selo = [(n, "") for n in fora] + [(x, "") for x in sorted(glob.glob(f"{DEV}/*C*"))]        # a placa pode chegar depois, com tudo ligado
    for a in sorted(glob.glob(f"{PROC}/card*/eld#*")):
        try:
            t = open(a).read()
        except OSError:
            continue
        if re.search(r"eld_valid\s+1", t):
            selo.append((a, t))
    if selo == _guarda["selo"]:
        return _guarda["quer"]
    quer = {}
    for p in sorted({int(re.search(r"card(\d+)/", a.replace("\\", "/"))[1]) for a, t in selo if t}):
        if not os.access(f"{DEV}/controlC{p}", os.R_OK | os.W_OK):
            continue
        e = _elds(p)
        if e is None:
            return None
        for d, b in sorted(e.items()):
            nome = nome_eld(b)
            if nome and nome not in fora and os.access(f"{DEV}/pcmC{p}D{d}p", os.R_OK | os.W_OK):
                base = i = PREFIXO + re.sub(r"[^a-z0-9]+", "_", nome.lower()).strip("_")
                n = 2
                while i in quer:        # dois monitores iguais
                    i, nome, n = f"{base}_{n}", f"{nome.rsplit(' (', 1)[0]} ({n})", n + 1
                quer[i] = (nome, f"hw:{p},{d}")
    _guarda.update(selo=selo, quer=quer)
    return quer


def _abertas():
    """{nome da saida: (numero do modulo, "hw:x,y")} das que ja criamos. Le do proprio PipeWire: vale tambem se um dos dois reiniciou."""
    cod, t = _roda("pactl", "list", "short", "modules")
    if cod:
        return None
    return {m[2]: (m[1], m[3]) for m in re.finditer(rf"^(\d+)\tmodule-alsa-sink\t.*?sink_name=({PREFIXO}\w+) device=(\S+)", t, re.M)}


def _acorda(i):
    """Uma saida que nunca tocou ignora o volume que se poe nela e comeca em 100%: toca um instante de silencio antes."""
    subprocess.run(["pw-cat", "-p", "--raw", "--format", "s16", "--rate", "48000", "--channels", "2", "--target", i, "-"], input=bytes(57600), capture_output=True, timeout=8)
    try:
        v = json.load(open(VISTOS))
    except (OSError, ValueError):
        v = []
    if i in v:
        return
    for _ in range(5):
        _roda("pactl", "set-sink-volume", i, f"{PRIMEIRO}%")
        time.sleep(.3)
        if f" {PRIMEIRO}%" in _roda("pactl", "get-sink-volume", i)[1]:
            break
    else:
        return print(f"[som do monitor] {i}: nao aceitou o volume inicial", flush=True)      # tenta de novo na proxima vez
    os.makedirs(os.path.dirname(VISTOS), exist_ok=True)
    with open(VISTOS + ".tmp", "w") as f:
        json.dump([*v, i], f)
    os.replace(VISTOS + ".tmp", VISTOS)


def _cria(i, nome, hw):
    # prioridade baixa: nunca vira a saida sozinha. Sem dormir: o monitor leva um instante para acordar e comeria o inicio do som
    cod, _ = _roda("pactl", "load-module", "module-alsa-sink", f"sink_name={i}", f"device={hw}", "rate=48000", "channels=2",
                   f"sink_properties=\"device.description='{nome}' node.description='{nome}' priority.session=500 session.suspend-timeout-seconds=0\"")
    if (i, hw, cod) != _guarda["falhou"]:
        print(f"[som do monitor] {nome} em {hw}: {'pronto' if not cod else 'nao abriu'}", flush=True)
    _guarda["falhou"] = (i, hw, cod) if cod else None
    if not cod:
        _acorda(i)


def confere():
    """Deixa as saidas iguais aos monitores ligados. Chamado a cada poucos segundos."""
    if not _trava.acquire(blocking=False):
        return
    try:
        quer, tem = ligados(), _abertas()
        if quer is None or tem is None:
            return
        some = [i for i, (_, hw) in tem.items() if quer.get(i, ("", ""))[1] != hw]
        # o monitor pisca ao acordar ou trocar de resolucao: so tira na segunda vez seguida
        _guarda["falta"] = _guarda["falta"] + 1 if some else 0
        if some and _guarda["falta"] < 2:
            return
        for i in some:
            _roda("pactl", "unload-module", tem.pop(i)[0])
            print(f"[som do monitor] {i} saiu", flush=True)
        for i, (nome, hw) in quer.items():
            if i not in tem:
                _cria(i, nome, hw)
    except (OSError, subprocess.TimeoutExpired) as e:
        print(f"[som do monitor] {e!r}", flush=True)
    finally:
        _trava.release()
