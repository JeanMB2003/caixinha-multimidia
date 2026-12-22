"""Bluetooth (servico caixinha-bt, porta 8095) e Wi-Fi (sistema_pc, com nmcli)."""
import json
import sys
import urllib.request

from nucleo.conexoes import conexao

API = conexao("MA_URL", "http://127.0.0.1:8095").rstrip("/")


def bt():
    with urllib.request.urlopen(API + "/estado", timeout=3) as r:
        d = json.load(r)
    c = d.get("conectado") or {}
    usados = [{**p, "on": p["mac"] == c.get("mac"), "novo": False} for p in d.get("pareados", [])]
    return {"ligado": bool(d.get("bt_ligado")), "texto": d.get("bluetooth") or "", "procurando": bool(d.get("procurando")),
            "itens": sorted(usados, key=lambda p: not p["on"]) + [{**p, "on": False, "novo": True} for p in d.get("proximos", [])]}


def bt_manda(comando, valor=""):
    q = urllib.request.Request(API + "/comando", data=json.dumps({"comando": comando, "valor": valor}).encode(),
                               headers={"Content-Type": "application/json"}, method="POST")
    urllib.request.urlopen(q, timeout=6).read()


def _pc():
    if "/opt/caixinha-bt" not in sys.path:
        sys.path.append("/opt/caixinha-bt")
    import sistema_pc
    return sistema_pc


def wifi(procura=False):
    d = _pc().wifi(procura)
    return {"tem": bool(d.get("tem") and d.get("pronto")), "falta": d.get("falta") or ("" if d.get("tem") else "Sem adaptador Wi-Fi"),
            "ligado": bool(d.get("ligado")), "rede": d.get("rede") or "", "itens": d.get("redes") or []}


def wifi_muda(dados):
    """Devolve o texto do erro ("" = deu certo)."""
    try:
        _pc().muda_wifi(dados)
        return ""
    except Exception as e:
        return str(e) if type(e).__name__ == "Falha" else "O Wi-Fi da caixinha não respondeu"
