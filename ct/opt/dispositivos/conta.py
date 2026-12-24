"""Conta Tuya: o codigo de usuario vira um QR, o celular escaneia e a lista de aparelhos chega com as chaves.
So serve para buscar as chaves: a entrada na conta nao fica guardada em lugar nenhum."""
import logging
import os

import requests
from tuya_sharing import LoginControl, Manager, SharingTokenListener

logging.getLogger("tuya_sharing").disabled = True      # o registro dela mostra respostas com chaves
CLIENTE, ESQUEMA = os.environ.get("TUYA_CLIENTE", ""), os.environ.get("TUYA_ESQUEMA", "")


class Falha(Exception):
    """O texto vai para a tela."""


class _Mudo(SharingTokenListener):
    def update_token(self, token_info):
        pass


def pede_qr(codigo):
    if not CLIENTE:
        raise Falha("Falta a identificação da Tuya em /etc/dispositivos/tuya.env")
    try:
        r = LoginControl().qr_code(CLIENTE, ESQUEMA, codigo)
    except (requests.RequestException, ValueError):
        raise Falha("A Tuya não respondeu. Confira a internet") from None
    if not r.get("success"):
        raise Falha("A Tuya não aceitou esse código. Confira no app e tente de novo")
    return r["result"]["qrcode"]


def escaneou(ficha, codigo):
    """None enquanto o celular nao confirmou; depois, os dados da entrada."""
    try:
        ok, r = LoginControl().login_result(ficha, CLIENTE, codigo)
    except (requests.RequestException, ValueError):
        return None
    return r if ok else None


def aparelhos(r, codigo):
    try:
        m = Manager(CLIENTE, codigo, r["terminal_id"], r["endpoint"], {k: r[k] for k in ("t", "uid", "expire_time", "access_token", "refresh_token")}, _Mudo())
        m.update_device_cache()
    except Exception as e:      # a biblioteca levanta tipos variados
        raise Falha(f"Entrei na conta, mas a lista não veio ({type(e).__name__})") from None
    return [{"id": d.id, "chave": getattr(d, "local_key", "") or "", "nome": d.name or d.product_name or "Aparelho", "categoria": d.category or "", "produto": d.product_id or "",
             "modelo": d.product_name or "", "local": bool(d.support_local), "central": bool(getattr(d, "node_id", ""))} for d in m.device_map.values()]
