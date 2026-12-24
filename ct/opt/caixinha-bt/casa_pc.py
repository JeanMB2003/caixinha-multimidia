"""A casa para quem esta fora da tela: app do Windows (/pc/casa), pagina web (127.0.0.1:8095/casa) e telinha (8096/api/...).
Lista e comandos saem do motor Tuya (casa_local). Os ajustes da voz vao pelo programa de voz (voz_local).

  GET  casa?v=<versao>&espera=<s>   segura a resposta ate algo mudar -> {"fonte": "tuya", "ok", "erro", "v", "itens": {id: item}}
  POST casa {"id", e um de: "on": bool | "faz": "toca" | "brilho": 1..100 | "tom": 0..1 | "cor": "#rrggbb" | "nome": texto} -> {"ok": true}
       "nome" troca o nome no proprio motor: vale em todo lugar
       {"id": "camera.<x>", e um de: "olha": true | "gira": "1"|"3"|"5"|"7"|"" | "posicao": id | "dp" e "v"}   so controles, sem imagem (casa_local.camera)
       a lista traz as cameras em "cameras": {id: {"nome", "area", "ligado", "fora", "gira", "opcoes", "posicoes"}}; quem nao conhece ignora
       {"id": "cover.<ref>", "faz": "abre" | "para" | "fecha"}   cortina. Portao ("pergunta": true): abrir e fechar pedem "certeza": true; sem ela, {"erro", "confirma": true}
       "outros": {"cover.<ref>" ou "sensor.<ref>": {"ref", "nome", "area", "tipo", "ligado", "fora", "pergunta", "medidas"}}; na tomada que mede, "consumo": "842 W"
       "ref" diz qual aparelho e em /pc/aparelhos (aparelhos_pc.py)
       na lista, "cor" e a cor de agora, ou "" quando a luz esta branca ou apagada
"""
import base64
import hmac
import io
import json
import os
import re
import socket
import sys
import threading
import time
import wave

if "/opt/multimidia" not in sys.path:
    sys.path.append("/opt/multimidia")
import aparelhos_pc
import casa_ha as ch
import casa_local as cl
import voz_local
from sistema_pc import Falha

CHAVE = "/var/lib/multimidia/telinha/casa.chave"      # a telinha usa no lugar do token; sem o arquivo, a porta dela nao existe
QUIRON = os.environ.get("QUIRON_SOQUETE", "/run/quiron/quiron.sock")
VOZ = {"volume": "volume", "agc": "agc", "ruido": "ruido", "palavra": "palavra1", "sens": "sens1", "pensa": "pensa"}      # nome no app do PC -> em voz_local
_cond, _um = threading.Condition(), {"casa": None, "v": 0, "erro": ""}


def _andou(*_a):
    with _cond:
        _um["v"] += 1
        _cond.notify_all()


def _casa():
    with _cond:
        novo = _um["casa"] is None
        if novo:
            _um["v"] = int(time.time() * 1000)      # depois de reiniciar, versao antiga nao pode coincidir
            _um["casa"] = cl.Local(_andou, lambda t: (_um.update(erro=t or ""), _andou()), ao_camera=_andou)
    fim = time.time() + 2
    while novo and not _um["casa"].estados and not _um["erro"] and time.time() < fim:      # so na primeira vez
        time.sleep(.05)
    return _um["casa"]


def aparelhos():
    """O cadastro pelo app do Windows (aparelhos_pc.py), em cima da mesma ligacao com o motor."""
    c = _casa()
    with _cond:
        if not _um.get("ap"):
            _um["ap"] = aparelhos_pc.Aparelhos(c)
    return _um["ap"]


def item(c, e, st):
    a, modos = st["attributes"], set(st["attributes"].get("supported_color_modes") or [])
    k, b = a.get("color_temp_kelvin"), a.get("brightness")
    return {"id": e, "nome": c.nomes_curtos.get(e, e), "area": c.areas.get(e, ""), "dom": e.split(".")[0], "on": st["state"] == "on", "fora": st["state"] == "unavailable",
            "brilho": round(b / 2.55) if b else 0, "regula": bool(modos - {"onoff"}), "quente": "color_temp" in modos, "colorida": "hs" in modos,
            "tom": max(0, min(1, (k - cl.QUENTE) / (cl.FRIO - cl.QUENTE))) if k else .5, "cor": cl.cor(a), "ref": c.de_quem(e)["ref"], "consumo": c.consumo.get(e, ""), "ic": ch.ha_icone(st), "s": st["state"], "a": a, "lc": st.get("lc", 0)}


def le(v=None, espera=0):
    c, fim = _casa(), time.monotonic() + min(espera, 25)
    while time.monotonic() < fim and str(_um["v"]) == str(v):
        with _cond:
            if str(_um["v"]) == str(v):
                _cond.wait(min(2, max(.01, fim - time.monotonic())))
    v = _um["v"]
    return {"fonte": "tuya", "ok": c.ok, "erro": _um["erro"], "v": v, "itens": {e: item(c, e, s) for e, s in list(c.estados.items())}, "cameras": c.cameras, "outros": c.outros}


def _nome(e, novo):
    c = _casa()
    erro, novo, fim = c.nome(e, novo), " ".join(novo.split())[:40], time.monotonic() + 3
    while not erro and c.nomes_curtos.get(e) != novo:      # so diz que deu quando o motor contou o nome novo
        if time.monotonic() > fim:
            erro = "A caixinha não confirmou o nome"
        time.sleep(.03)
    if erro:
        raise Falha(erro)
    return {"ok": True}


def faz(d):
    e, x = str(d.get("id") or ""), {}
    if e.startswith("camera."):
        if not {"olha", "gira", "posicao", "dp"} & d.keys():
            raise ValueError
        erro = _casa().camera(e, d)
        if erro:
            raise Falha(erro)
        return {"ok": True}
    if e.startswith("cover."):
        if d.get("faz") not in ("abre", "para", "fecha"):
            raise ValueError
        erro = _casa().cortina(e, d["faz"], d.get("certeza"))
        if erro == cl.CONFIRME:
            raise aparelhos_pc.Recusa(erro, confirma=True)
        if erro:
            raise Falha(erro)
        return {"ok": True}
    if isinstance(d.get("nome"), str):
        return _nome(e, d["nome"])
    num = lambda n, a, b: isinstance(d.get(n), (int, float)) and not isinstance(d[n], bool) and a <= d[n] <= b      # noqa: E731
    if isinstance(d.get("on"), bool):
        s = "homeassistant/turn_" + ("on" if d["on"] else "off")
    elif d.get("faz") == "toca":
        s = "homeassistant/toggle"
    elif num("brilho", 1, 100):
        s, x = "light/turn_on", {"brightness_pct": d["brilho"]}
    elif num("tom", 0, 1):
        s, x = "light/turn_on", {"color_temp_kelvin": round(cl.QUENTE + (cl.FRIO - cl.QUENTE) * d["tom"])}
    elif re.fullmatch(r"#[0-9a-fA-F]{6}", str(d.get("cor") or "")):
        s, x = "light/turn_on", {"rgb_color": [int(d["cor"][i:i + 2], 16) for i in (1, 3, 5)]}
    else:
        raise ValueError
    erro = _casa().servico(s, {"entity_id": e, **x})
    if erro:
        raise Falha(erro)
    return {"ok": True}


# ---------------------------------------------------------------- telinha: le os botoes, busca, comanda e troca o nome
def telinha(caminho, d, autoriza):
    """(codigo, corpo) para /api/template e /api/services/<x>, ou None se nao e com ela."""
    try:
        with open(CHAVE, encoding="utf8") as f:
            chave = f.read().strip()
    except OSError:
        return None
    if len(chave) < 16 or not hmac.compare_digest((autoriza or "").encode(), ("Bearer " + chave).encode()):
        return 401, b"{}"
    svc, t = caminho.partition("/api/services/")[2], str(d.get("template") or "")
    lista, busca = re.search(r"for e in \[((?:'[a-z0-9_.]+',?)*)\]", t), re.search(r"set q = '([^'{}%]*)'", t)
    if svc and not re.fullmatch(r"(light|homeassistant)/(turn_on|turn_off|toggle)|casa/nome", svc) or not svc and not lista and not busca:
        return 400, b"{}"
    try:
        c = _casa()
        if svc:
            try:
                erro = "" if svc == "casa/nome" and _nome(str(d.get("entity_id") or ""), str(d.get("nome") or "")) else c.servico(svc, d)
            except Falha as e:
                erro = str(e)
            return (409, json.dumps({"erro": erro}, ensure_ascii=False).encode()) if erro else (200, b"[]")
        if lista:
            est = c.estados
            return 200, json.dumps([{"e": e, "n": c.nomes_curtos.get(e, e), "s": est[e]["state"], "a": est[e]["attributes"]} if e in est else {"e": e, "n": e, "s": "unavailable", "a": {}}
                                    for e in re.findall(r"'([a-z0-9_.]+)'", lista[1])], ensure_ascii=False).encode()
        q = ch.sem_acento(busca[1]).strip()
        return 200, "".join(f"{e}\t{c.nomes_curtos[e]}\t{s['state']}\n" for e, s in list(c.estados.items()) if q in ch.sem_acento(c.nomes_curtos[e]) or q in e).encode()
    except (OSError, ValueError, TypeError, KeyError) as e:
        print("[casa] telinha:", type(e).__name__, flush=True)
        return 502, b"{}"


# ---------------------------------------------------------------- voz do app do Windows, sem token no PC
_voz, _trava_voz = [], threading.Lock()


def programa_de_voz():
    with _trava_voz:
        novo = not _voz
        if novo:
            _voz.append(voz_local.VozLocal(lambda _e: None))
    fim = time.time() + 2
    while novo and time.time() < fim and not (_voz[0].ok and voz_local.MUDO in _voz[0].estados):      # so na primeira vez
        time.sleep(.05)
    return _voz[0]


def voz(d=None):
    p = programa_de_voz()
    if d:
        k, v = d["k"], d["v"]
        if k == "mudo":
            if not p.mudo(bool(v)):
                raise Falha("O programa de voz não confirmou. O microfone pode estar ligado")
            return {"ok": True}
        e = voz_local.DEMAIS[VOZ[k]]
        if e not in p.estados:
            raise Falha("O programa de voz não respondeu")
        s, x = {"number": ("number/set_value", "value"), "select": ("select/select_option", "option")}.get(e.split(".")[0], ("", ""))
        p.servico(s or "switch/turn_" + ("on" if v else "off"), {"entity_id": e, **({x: float(v) if x == "value" else str(v)} if x else {})})
        return {"ok": True}
    um = {k: p.estados.get(voz_local.MUDO if k == "mudo" else voz_local.DEMAIS.get(VOZ.get(k))) for k in ("mudo", *VOZ, "fim")}      # "fim" era do Home Assistant: vazio, e o app esconde
    return {k: s and {"v": s["state"], "ops": s["attributes"].get("options")} for k, s in um.items()}


def conversa(texto):
    """Um pedido escrito, para o Quiron. Devolve o que ele respondeu."""
    texto = " ".join(str(texto or "").split())[:400]
    if not texto:
        raise Falha("Escreva um pedido")
    marca, fim = "pc-" + os.urandom(6).hex(), time.monotonic() + 90
    try:
        with socket.socket(socket.AF_UNIX) as s:
            s.settimeout(90)
            s.connect(QUIRON)
            s.sendall((json.dumps({"faz": "pede", "texto": texto, "ensaio": False, "voz": "nao", "marca": marca, "origem": "app"}) + "\n").encode())
            with s.makefile(encoding="utf8") as f:
                for x in f:
                    p = next((p for p in json.loads(x)["estado"]["pedidos"] if p.get("marca") == marca and p["fase"] == "pronto"), None)
                    if p:
                        return {"texto": p.get("resposta") or "Feito", "erro": bool(p.get("erro"))}
                    if time.monotonic() > fim:
                        break
    except (OSError, ValueError, KeyError):
        pass
    raise Falha("O Quíron não respondeu")


def fala(pcm):
    """O que a pessoa disse no microfone do PC (16 kHz, 16 bits, um canal): vira texto, pedido e voz de volta."""
    if "/opt/quiron" not in sys.path:
        sys.path.append("/opt/quiron")
    import wyoming
    try:
        texto = wyoming.transcreve(pcm)
    except (OSError, ValueError):
        raise Falha("O servidor de voz não respondeu") from None
    if not texto:
        raise Falha("Chame de novo e fale mais perto.")
    r, som = conversa(texto), ""
    try:
        rate, b, _ = wyoming.fala(r["texto"])
        w = io.BytesIO()
        with wave.open(w, "wb") as f:
            f.setnchannels(1); f.setsampwidth(2); f.setframerate(rate); f.writeframes(b)
        som = base64.b64encode(w.getvalue()).decode()
    except (OSError, ValueError):
        pass      # sem voz: a resposta escrita ainda serve
    return {"ouvi": texto, **r, "som": som}
