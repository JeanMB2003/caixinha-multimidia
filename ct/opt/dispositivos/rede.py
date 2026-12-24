"""Aparelhos Tuya na rede: escuta o anuncio que cada um faz sozinho."""
import json
import logging
import select
import socket
import threading
import time

import tinytuya

logging.getLogger("tinytuya").setLevel(logging.CRITICAL)
PORTAS = (6666, 6667, 7000)
SUMIU = 90      # segundos sem anuncio: saiu da rede


def abre_anuncio(d):
    try:
        x = json.loads(tinytuya.decrypt_udp(d))
        return {"id": x["gwId"], "ip": x["ip"], "versao": float(x["version"]), "produto": x.get("productKey") or ""}
    except Exception:      # qualquer coisa que nao seja um anuncio
        return None


class Escuta:
    def __init__(self, avisa, portas=PORTAS):
        """avisa(): alguem entrou, saiu ou trocou de endereco."""
        self.vistos, self._avisa, self._portas = {}, avisa, portas
        threading.Thread(target=self._laco, daemon=True).start()

    def _laco(self):
        ss = []
        for p in self._portas:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind(("", p)); ss.append(s)
            except OSError as e:
                print("escuta", p, e, flush=True)
        while ss:
            mudou = False
            for s in select.select(ss, [], [], 5)[0]:
                d, de = s.recvfrom(4096)
                a = abre_anuncio(d)
                if a and a["ip"] == de[0]:      # o anuncio tem de vir do proprio aparelho
                    v = self.vistos.get(a["id"])
                    mudou |= not v or v["ip"] != a["ip"] or v["versao"] != a["versao"]
                    self.vistos[a["id"]] = {**a, "quando": time.monotonic()}
            for i in [i for i, v in list(self.vistos.items()) if time.monotonic() - v["quando"] > SUMIU]:
                self.vistos.pop(i); mudou = True
            if mudou:
                self._avisa()
