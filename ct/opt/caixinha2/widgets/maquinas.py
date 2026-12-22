"""Servidor: uso, conteineres/maquinas e discos (Proxmox)."""
import socket
import time

from nucleo import sistema

_px = None
_hora = [0, []]          # quando leu e a ultima hora: [cpu, ram] por minuto


def px():
    global _px
    _px = _px or sistema.Proxmox()
    return _px


def gb(b):
    return f"{b / 1024 ** 3:.1f}".replace(".", ",").removesuffix(",0")


def hora():
    """O Proxmox guarda um ponto por minuto; so pergunta de novo depois de um."""
    if time.time() - _hora[0] > 60:
        _hora[0] = time.time()
        try:
            l = px().req(f"/nodes/{px().node}/rrddata?timeframe=hour&cf=AVERAGE") or []
            _hora[1] = [[round(100 * p["cpu"], 1), round(100 * p["memused"] / p["memtotal"], 1)] for p in l if p.get("cpu") is not None and p.get("memused") and p.get("memtotal")]
        except Exception as e:
            print("ultima hora:", type(e).__name__, flush=True)
    return _hora[1]


def uso():
    no, g, v, t = px().req(f"/nodes/{px().node}/status"), sistema.nvidia(), sistema.vega(), sistema.temp_cpu()
    m, d = no.get("memory") or {}, no.get("rootfs") or {}
    usa, tot, carga = m.get("used", 0), m.get("total") or 1, str((no.get("loadavg") or ["0"])[0]).replace(".", ",")
    itens = [{"n": "CPU", "v": round(100 * no.get("cpu", 0)), "a": f"{t:.0f} °C" if t else "", "b": f"carga {carga}", "cor": "#4FA3E8"},
             {"n": "RAM", "v": round(100 * usa / tot), "a": f"{gb(usa)} de {tot / 1024 ** 3:.0f} GB", "b": f"{gb(tot - usa)} GB livres", "cor": "#E8961E"}]
    partes = []
    if g:
        itens.append({"n": "GPU", "v": round(g["uso"]), "a": f"{g['temp']:.0f} °C", "b": f"{g['watts']:.0f} W", "cor": "#35C27E"})
        partes.append({"n": "Memória da GPU", "v": 100 * g["vram"] / max(1, g["vram_total"]), "t": f"{g['vram'] / 1024:.1f} de {g['vram_total'] / 1024:.0f} GB".replace(".", ","), "cor": "#35C27E"})
    if v:
        partes.append({"n": "Vídeo integrado", "v": v["uso"], "t": f"{v['vram'] / 1024 ** 2:.0f} MB", "cor": "#9A7BE8"})
    if d.get("total"):
        partes.append({"n": "Disco do sistema", "v": 100 * d["used"] / d["total"], "t": f"{gb(d['used'])} de {d['total'] / 1024 ** 3:.0f} GB", "cor": "#4FA3E8"})
    return {"itens": itens, "partes": partes, "hist": hora(), "ligado": sistema.dur(no.get("uptime", 0))}


def lista():
    eu, out = socket.gethostname(), []
    for tipo, selo in (("lxc", "CT"), ("qemu", "VM")):
        for m in px().req(f"/nodes/{px().node}/{tipo}") or []:
            if m.get("template"):
                continue
            tot = m.get("maxmem") or 1
            out.append({"id": int(m["vmid"]), "tipo": tipo, "selo": selo, "nome": m.get("name") or str(m["vmid"]), "on": m.get("status") == "running",
                        "cpu": round(100 * m.get("cpu", 0)), "v": 100 * m.get("mem", 0) / tot, "mem": f"{gb(m.get('mem', 0))} de {gb(tot)} GB",
                        "eu": m.get("name") == eu})
    return sorted(out, key=lambda m: (not m["on"], m["id"]))


def acao(tipo, vmid, qual):
    if tipo not in ("lxc", "qemu") or qual not in ("start", "shutdown", "reboot"):
        return
    px().acao(tipo, int(vmid), qual)
