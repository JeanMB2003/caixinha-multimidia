"""
sistema_pc - o servidor (Proxmox) e o Wi-Fi da caixinha para o app do Windows. Rotas em pc_mais.py.

O token do Proxmox (o mesmo do app Sistema, /etc/multimidia/proxmox.env) nunca sai daqui: o PC recebe so os numeros.
Wi-Fi: so existe se o Proxmox entregar uma placa a este container. Le /sys e, para mexer, usa o NetworkManager.
"""
import collections
import glob
import json
import os
import re
import shutil
import ssl
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

ENV = "/etc/multimidia/proxmox.env"
REDES = "/sys/class/net"
VEGA = "/sys/class/drm/card1/device"
ACOES = ("start", "shutdown", "stop", "reboot")


class Falha(Exception):
    """Mensagem pronta para a tela do PC."""


def _le(p):
    try:
        with open(p, encoding="utf8") as f:
            return f.read().strip()
    except OSError:
        return ""


# ---------------------------------------------------------------- Proxmox
_trava = threading.Lock()
_hist = collections.deque(maxlen=240)  # (t, cpu, ram, gpu)
_cache = {"em": 0, "dados": None}


def _conf():
    c = dict(l.split("=", 1) for l in _le(ENV).splitlines() if "=" in l)
    return c.get("PVE_URL", "").strip().rstrip("/"), c.get("PVE_NODE", "").strip(), c.get("PVE_TOKEN", "").strip()


def configurado():
    url, no, token = _conf()
    return bool(url and no and token)


def _req(caminho, metodo="GET", dados=None):
    url, _no, token = _conf()
    ctx = ssl.create_default_context()
    ctx.check_hostname = False  # certificado proprio do Proxmox, so na rede de casa
    ctx.verify_mode = ssl.CERT_NONE
    corpo = urllib.parse.urlencode(dados).encode() if dados else None
    r = urllib.request.Request(url + "/api2/json" + caminho, data=corpo, method=metodo, headers={"Authorization": "PVEAPIToken=" + token})
    try:
        with urllib.request.urlopen(r, timeout=6, context=ctx) as f:
            return json.load(f).get("data")
    except urllib.error.HTTPError as e:
        raise Falha("O Proxmox recusou o acesso da caixinha" if e.code in (401, 403) else f"O Proxmox respondeu com erro {e.code}") from None
    except (OSError, ValueError):
        raise Falha("O Proxmox não respondeu") from None


def _nvidia():
    try:
        o = subprocess.run(["nvidia-smi", "--query-gpu=name,utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw",
                            "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=4).stdout.strip().split("\n")[0].split(", ")

        def n(x):
            try:
                return float(x)
            except ValueError:
                return None  # "[N/A]"
        return {"nome": o[0].replace("NVIDIA GeForce ", ""), "uso": n(o[1]), "vram": n(o[2]), "vram_total": n(o[3]), "temp": n(o[4]), "watts": n(o[5])}
    except (OSError, IndexError, subprocess.SubprocessError):
        return None


def _vega():
    uso, vram = _le(VEGA + "/gpu_busy_percent"), _le(VEGA + "/mem_info_vram_used")
    return {"uso": int(uso), "vram": round(int(vram) / 1048576)} if uso.isdigit() and vram.isdigit() else None


def _temp_cpu():
    for h in glob.glob("/sys/class/hwmon/hwmon*"):
        if _le(h + "/name") in ("k10temp", "coretemp", "zenpower"):
            t = _le(h + "/temp1_input")
            return round(int(t) / 1000) if t.isdigit() else None
    return None


def _esta():
    try:
        import local
        return int(local.ct_id())
    except Exception:
        return 0


def sistema():
    if not configurado():
        return {"configurado": False}
    with _trava:  # varios pedidos juntos: um so vai ao Proxmox
        if _cache["dados"] and time.time() - _cache["em"] < 2:
            return _cache["dados"]
        no = _conf()[1]
        s, g = _req(f"/nodes/{no}/status") or {}, _req("/cluster/resources?type=vm") or []
        gpu, mem, info, disco = _nvidia(), s.get("memory") or {}, s.get("cpuinfo") or {}, s.get("rootfs") or {}
        cpu, ram = 100 * (s.get("cpu") or 0), 100 * mem.get("used", 0) / (mem.get("total") or 1)
        if not _hist or time.time() - _hist[-1][0] > 90:  # comeca com os ultimos minutos do Proxmox
            _hist.clear()
            try:
                for p in (_req(f"/nodes/{no}/rrddata?timeframe=hour&cf=AVERAGE") or [])[-10:]:
                    if p.get("cpu") is not None and p.get("memtotal"):
                        _hist.append((p["time"], p["cpu"] * 100, 100 * p.get("memused", 0) / p["memtotal"], None))
            except Falha:
                pass
        t = time.time()
        _hist.append((t, cpu, ram, gpu["uso"] if gpu else None))
        esta, versao = _esta(), (s.get("pveversion") or "").split("/")
        d = {"configurado": True, "no": no, "versao": versao[1] if len(versao) > 1 else "", "ligado": s.get("uptime", 0),
             "cpu": round(cpu, 1), "modelo": re.sub(r"^(AMD|Intel\(R\))\s+|\s+(with|CPU)\b.*|\((R|TM)\)|\s+\d+-Core.*", "", info.get("model", "")).strip(),
             "threads": info.get("cpus"), "carga": (s.get("loadavg") or [None])[0], "temp": _temp_cpu(),
             "ram": {"usado": mem.get("used", 0), "total": mem.get("total", 0)}, "disco": {"usado": disco.get("used", 0), "total": disco.get("total", 0)},
             "gpu": gpu, "vega": _vega(), "hist": [[round(x[0]), round(x[1], 1), round(x[2], 1), x[3]] for x in _hist if x[0] > t - 600],
             "maquinas": [{"id": x["vmid"], "nome": x.get("name") or str(x["vmid"]), "tipo": x.get("type", "lxc"), "ligada": x.get("status") == "running",
                           "cpu": round(100 * (x.get("cpu") or 0), 1), "mem": x.get("mem", 0), "max": x.get("maxmem", 0), "esta": x["vmid"] == esta}
                          for x in sorted(g, key=lambda x: x.get("vmid", 0)) if x.get("node") in (None, no) and not x.get("template")]}
        _cache.update(em=t, dados=d)
        return d


def mexe(d):
    """{alvo: "servidor" | numero da maquina, acao}. A confirmacao e feita na tela do PC."""
    acao, no = d.get("acao"), _conf()[1]
    if acao not in ACOES or not configurado():
        raise Falha("Pedido inválido")
    if d.get("alvo") == "servidor":
        if acao not in ("reboot", "shutdown"):
            raise Falha("Pedido inválido")
        _req(f"/nodes/{no}/status", "POST", {"command": acao})
    else:
        m = next((x for x in sistema().get("maquinas", []) if x["id"] == d.get("alvo")), None)
        if not m:
            raise Falha("Essa máquina não existe mais")
        _req(f"/nodes/{no}/{'qemu' if m['tipo'] == 'qemu' else 'lxc'}/{m['id']}/status/{acao}", "POST")
    _cache["em"] = 0
    return {"ok": True}


# ---------------------------------------------------------------- Wi-Fi
def placa():
    for p in sorted(glob.glob(REDES + "/*")):
        if os.path.exists(p + "/phy80211") or os.path.exists(p + "/wireless"):
            return os.path.basename(p)
    return ""


def _nm(*a, ms=15, entrada=None):
    # a tela e o conector apontam o D-Bus do sistema para o do servidor (Bluetooth); o NetworkManager e o daqui de dentro
    amb = {k: v for k, v in os.environ.items() if k != "DBUS_SYSTEM_BUS_ADDRESS"}
    try:
        r = subprocess.run(["nmcli", *a], capture_output=True, text=True, timeout=ms, input=entrada, env={**amb, "LC_ALL": "C.UTF-8", "LANG": "C.UTF-8"})
    except (OSError, subprocess.SubprocessError):
        raise Falha("O Wi-Fi da caixinha demorou para responder") from None
    if r.returncode:
        e = (r.stderr + r.stdout).lower()
        raise Falha("A caixinha não tem permissão para mudar o Wi-Fi" if "authoriz" in e or "privileg" in e else
                    "Senha errada" if "secrets were required" in e or "802-11-wireless-security" in e else
                    "Essa rede não está mais por perto" if "no network with ssid" in e else "Não consegui conectar nessa rede")
    return r.stdout


def _campos(l):
    """Linha do nmcli -t: separada por ':' e com '\\:' dentro dos nomes."""
    return [re.sub(r"\\(.)", r"\1", x) for x in re.split(r"(?<!\\):", l)]


def _salvas():
    return {c[0] for c in map(_campos, _nm("-t", "-f", "NAME,TYPE", "connection").splitlines()) if c[1:] == ["802-11-wireless"]}


def wifi(procura=False):
    dev = placa()
    if not dev:
        return {"tem": False}
    r = {"tem": True, "placa": dev, "pronto": False, "ligado": False, "rede": "", "redes": []}
    if not shutil.which("nmcli"):
        return {**r, "falta": "Falta instalar o NetworkManager na caixinha"}
    try:
        estado = next((c for c in map(_campos, _nm("-t", "-f", "DEVICE,STATE,CONNECTION", "device").splitlines()) if c[0] == dev), None)
        r["ligado"] = _nm("-t", "radio", "wifi").strip() == "enabled"
    except Falha:
        return {**r, "falta": "O NetworkManager da caixinha não está respondendo"}
    if not estado or estado[1] == "unmanaged":
        return {**r, "falta": "A placa ainda não foi assumida pelo NetworkManager"}
    r["pronto"] = True
    if not r["ligado"]:
        return r
    salvas = _salvas()
    r["salvas"] = sorted(salvas)
    vistas = {}
    for c in map(_campos, _nm("-t", "-f", "IN-USE,SSID,SIGNAL,SECURITY", "device", "wifi", "list", "ifname", dev, "--rescan", "yes" if procura else "auto", ms=25).splitlines()):
        if len(c) < 4 or not c[1]:
            continue
        n = {"nome": c[1], "sinal": int(c[2] or 0), "senha": c[3] not in ("", "--"), "em_uso": c[0].strip() == "*", "salva": c[1] in salvas}
        v = vistas.get(c[1])
        if not v or n["em_uso"] or (n["sinal"] > v["sinal"] and not v["em_uso"]):
            vistas[c[1]] = n
    r["redes"] = sorted(vistas.values(), key=lambda x: (not x["em_uso"], -x["sinal"]))[:25]
    r["rede"] = next((x["nome"] for x in r["redes"] if x["em_uso"]), "")
    return r


def muda_wifi(d):
    dev, op = placa(), d.get("op")
    if not dev:
        raise Falha("A caixinha não tem Wi-Fi")
    if op == "ligar":
        _nm("radio", "wifi", "on" if d.get("valor") else "off")
        time.sleep(1.5 if d.get("valor") else 0.3)
    elif op == "desconectar":
        _nm("device", "disconnect", dev)
    elif op == "conectar":
        nome, senha = str(d.get("nome") or ""), str(d.get("senha") or "")
        if not nome or len(nome.encode()) > 32 or nome.startswith("-") or "\0" in nome:
            raise Falha("Rede inválida")
        if senha and not 8 <= len(senha) <= 63:
            raise Falha("A senha do Wi-Fi tem de 8 a 63 caracteres")
        # --ask: a senha vai pela entrada, nao aparece na lista de processos
        antes = _salvas()
        try:
            _nm("--ask", "device", "wifi", "connect", nome, "ifname", dev, *(["hidden", "yes"] if d.get("oculta") else []), ms=60,
                entrada=senha + "\n" if senha else "\n")
        except Falha:
            if nome in _salvas() - antes:  # nao deu certo: nao guarda a rede com a senha errada
                try:
                    _nm("connection", "delete", "id", nome)
                except Falha:
                    pass
            raise
    elif op == "esquecer":
        nome = str(d.get("nome") or "")
        if nome not in _salvas():
            raise Falha("Essa rede não está salva")
        _nm("connection", "delete", "id", nome)
    else:
        raise Falha("Pedido inválido")
    return wifi()
