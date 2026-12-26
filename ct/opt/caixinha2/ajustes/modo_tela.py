"""Resolucao do monitor: escolher, testar por 15 segundos e so entao guardar. O sobe.sh pede a configuracao antes de abrir a interface.

tela-modo.json: {"modo": "1920x1080", "antes": "", "tenta": 0}. tenta 1 = acabou de escolher; 2 = na tela, esperando a pessoa confirmar."""
import glob
import hashlib
import json
import os
import re
import sys

ARQ = os.path.join(os.environ.get("CX_VAR", "/var/lib/multimidia"), "tela-modo.json")
RUN = os.environ.get("XDG_RUNTIME_DIR", "/run/som")
DRM = os.environ.get("CX_DRM", "/sys/class/drm")      # os testes usam outra pasta


def le():
    try:
        with open(ARQ) as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def grava(d):
    with open(ARQ + ".tmp", "w") as f:
        json.dump(d, f)
    os.replace(ARQ + ".tmp", ARQ)


# -- os outros monitores. segunda-tela.json: {"ligada": true, "tenta": 0, "fora": [...]}. Sem o arquivo, desligados. fora: os que a pessoa desligou um a um (selo)
SEGUNDA = os.path.join(os.path.dirname(ARQ), "segunda-tela.json")


def segunda():
    try:
        with open(SEGUNDA) as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _segunda_grava(d):
    d = {**d, "fora": d.get("fora", segunda().get("fora")) or []}
    if not d["fora"]:
        del d["fora"]
    with open(SEGUNDA + ".tmp", "w") as f:
        json.dump(d, f)
    os.replace(SEGUNDA + ".tmp", SEGUNDA)


def segunda_tenta():
    """Pode acender o segundo desta vez? Se a interface caiu duas vezes antes de ficar firme, ele se desliga sozinho."""
    d = segunda()
    if d.get("ligada") is not True:
        return False
    n = d.get("tenta") if isinstance(d.get("tenta"), int) else 0
    try:
        _segunda_grava({"ligada": n < 2, "tenta": n + 1 if n < 2 else 0})
    except OSError:
        return False      # sem poder contar as quedas, nao arrisca
    return n < 2


def segunda_firme():
    if segunda().get("ligada") is True:
        try:
            _segunda_grava({"ligada": True, "tenta": 0})
        except OSError:
            pass


def segunda_liga(sim, quem=""):
    """Escolha feita em Ajustes > Monitores; vale no proximo inicio da interface. quem: o monitor recusado, para nao perguntar por ele de novo."""
    try:
        _segunda_grava({"ligada": bool(sim), "tenta": 0, **({"quem": quem} if quem and not sim else {})})
        return True
    except OSError:
        return False


def selo(porta, placa=""):
    """Este monitor nesta saida (nome do Qt): dois iguais ficam separados."""
    return porta + " " + hashlib.md5(edid_cru(porta, placa)).hexdigest()[:8]


def fora(porta, placa=""):
    """A pessoa desligou este, e os outros continuam?"""
    l = segunda().get("fora")
    return isinstance(l, list) and bool(l) and selo(porta, placa) in l


def poe_fora(porta, sim):
    d, x = segunda(), selo(porta)
    l = [k for k in (d.get("fora") if isinstance(d.get("fora"), list) else []) if k != x and k.split(" ")[0] != porta] + ([x] if sim else [])
    try:
        _segunda_grava({**d, "fora": l})
        return True
    except OSError:
        return False


def nvidia(placa):
    """Nela o "disconnected" pode estar atrasado, ate alguem perguntar a placa. Intel e AMD mantem em dia."""
    try:
        with open(f"{DRM}/{os.path.basename(placa)}/device/uevent") as f:
            return "DRIVER=nvidia" in f.read().split()
    except OSError:
        return False


def escolhida():
    """Saida que a pessoa quer como tela da caixinha (tela-saida.txt, ex.: DP-1). Sem o arquivo, a de sempre: HDMI primeiro."""
    try:
        with open(os.path.join(os.path.dirname(ARQ), "tela-saida.txt")) as f:
            return f.read().strip()
    except OSError:
        return ""


APAGADOS = frozenset()      # nomes do Qt dos desligados no botao (partes/apagado.py): com cabo, mas e como se nao estivessem


def ligadas(placa, todas=False):
    """Saidas com monitor nesta placa. A escolhida primeiro, depois HDMI: um cabo a mais nao pode tomar o lugar da tela da caixinha."""
    r = []
    for d in glob.glob(f"{DRM}/{placa}-*"):
        try:
            with open(f"{d}/status") as f:
                n = os.path.basename(d)[len(placa) + 1:]
                if f.read().strip() == "connected" and (todas or nome_qt(n) not in APAGADOS):
                    r.append(n)
        except OSError:
            pass
    quer = escolhida()
    return sorted(r, key=lambda n: (n != quer, not n.startswith("HDMI"), n))


def nome_qt(nome):
    """HDMI-A-3 -> HDMI3, DVI-D-1 -> DVI1: como o Qt chama a saida."""
    q = re.fullmatch(r"([A-Za-z]+)(?:-[A-Z])?-(\d+)", nome)
    return q[1] + q[2] if q else ""


def saida():
    """("card1", "HDMI-A-2") da tela em uso."""
    try:
        with open(f"{RUN}/tela-modo") as f:
            m = re.match(r"hdmi (\S+) (card\d+)", f.read())
        return (m[2], m[1]) if m else ("", "")
    except OSError:
        return "", ""


def edid_cru(qt, placa=""):
    """O EDID do monitor na saida que o Qt chama assim (DP4), pela placa em uso."""
    placa = placa or saida()[0]
    for d in glob.glob(f"{DRM}/{placa}-*") if placa else []:
        if nome_qt(os.path.basename(d)[len(placa) + 1:]) == qt:
            try:
                with open(f"{d}/edid", "rb") as f:
                    return f.read()
            except OSError:
                pass
    return b""


def edid_da(qt):
    """(modelo, serie) dele."""
    from ajustes import conjunto      # aqui, e nao no alto: o sobe.sh roda este arquivo sozinho
    return conjunto.edid(edid_cru(qt))


def presentes():
    """As saidas com monitor, no nome do Qt. None se a placa nao respondeu nada."""
    placa = saida()[0]
    return {nome_qt(n) for n in ligadas(placa)} or None if placa else None


def outro():
    """Nome ("" se nao se sabe) de um segundo monitor que poderia ser aceso, ou None. Na NVIDIA o "disconnected" pode estar atrasado: None nao prova nada."""
    placa, eu = saida()
    if not eu:
        return None
    l = [n for n in ligadas(placa) if n != eu]
    return edid_da(nome_qt(l[0]))[0] if l else None


def acende(porta):
    """Reiniciar acende o monitor desta saida (nome do Qt)? A mesma regra do config(): todas as que tem monitor."""
    eu = saida()[1]
    return bool(eu) and porta != nome_qt(eu)


def modos():
    """Resolucoes 16:9 do monitor, da maior para a menor; a primeira da lista do monitor e a dele."""
    placa, nome = saida()
    try:
        with open(f"{DRM}/{placa}-{nome}/modes") as f:
            l = [x.strip() for x in f if re.fullmatch(r"\d+x\d+", x.strip())]
    except OSError:
        return {"lista": [], "dele": ""}
    s = {m for m in l if (lambda w, h: w * 9 == h * 16 and w >= 1280)(*map(int, m.split("x")))}
    return {"lista": sorted(s, key=lambda m: -int(m.split("x")[0])), "dele": l[0] if l else ""}


def escolhe(m):
    d = le()
    if m and m not in modos()["lista"]:
        return False
    grava({"modo": m, "antes": d.get("modo", ""), "tenta": 1})
    return True


def confirma():
    grava({"modo": le().get("modo", ""), "antes": "", "tenta": 0})


def volta():
    grava({"modo": le().get("antes", ""), "antes": "", "tenta": 0})


def _taxas(placa):
    """f(saida, resolucao) -> modo com a taxa escolhida (hz.py). Qualquer erro ali deixa como era: a tela tem de abrir."""
    try:
        import importlib
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        t = importlib.import_module("ajustes.hz")
        t.partida()
    except Exception as e:
        print("taxa:", type(e).__name__, e, file=sys.stderr)
        return lambda o, r: r

    def f(o, r):
        try:
            return t.modo(o, r, placa)
        except Exception as e:
            print("taxa:", type(e).__name__, e, file=sys.stderr)
            return r
    return f


def config(placa, nome):
    """Texto do eglfs.json. Quem ja estava em teste e reiniciou sem confirmar perde a vez."""
    d = le()
    if d.get("tenta") == 1:
        grava({**d, "tenta": 2})
    elif d.get("tenta"):
        volta()
        d = le()
    c = {"device": placa, "hwcursor": False, "pbuffers": True}
    hz = _taxas(os.path.basename(placa))
    eu = nome_qt(nome)
    meu = hz(eu, d.get("modo") or "") if eu else ""
    s = [{"name": eu, "mode": meu}] if meu and glob.glob(f"{DRM}/*-{nome}") else []
    # sem isto o Qt acende todos os monitores e escolhe sozinho em qual a interface aparece.
    # vale tambem para as saidas "sem monitor": a NVIDIA so atualiza essa lista quando alguem pergunta (medido em 25/12 com um DisplayPort)
    placa = os.path.basename(placa)
    if nome in ligadas(placa) and eu:
        outras = sorted(nome_qt(os.path.basename(p)[len(placa) + 1:]) for p in glob.glob(f"{DRM}/{placa}-*"))
        nv = nvidia(placa)
        ligada = [nome_qt(n) for n in ligadas(placa) if n != nome]
        # todas as que tem monitor. NVIDIA: as DisplayPort ficam abertas mesmo "sem monitor", porque a lista envelhece
        segundas = [o for o in outras if (o in ligada or nv and nome.startswith("HDMI") and o.startswith("DP")) and not fora(o, placa)]
        dois = segunda_tenta()
        if dois:
            s = [{**(s[0] if s else {"name": eu}), "primary": True, "virtualIndex": 0}]
        s += [{"name": o, "mode": "off"} for o in outras if o and o != eu and not (dois and o in segundas)]
        s += [{"name": o, "mode": m} for o in (segundas if dois else []) for m in [hz(o, "")] if m]
    if s:
        c["outputs"] = s
    return json.dumps(c)


if __name__ == "__main__":
    if len(sys.argv) > 2:
        print(config(sys.argv[1], sys.argv[2]))
    else:      # so a placa: diz em qual saida a interface vai
        print("".join(ligadas(os.path.basename(sys.argv[1]))[:1]))
