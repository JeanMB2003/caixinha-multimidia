"""
ftp_pc - servidor FTP das pastas compartilhadas (porta 2121). Quem liga, desliga e configura e o pc_mais.py.
Roda como o usuario som, so enxerga as pastas compartilhadas e avisa por linhas JSON quem esta conectado.
"""
import hashlib
import hmac
import ipaddress
import json
import os
import sys
import threading
import time

from pyftpdlib.authorizers import AuthenticationFailed, DummyAuthorizer
from pyftpdlib.filesystems import AbstractedFS
from pyftpdlib.handlers import FTPHandler, TLS_FTPHandler
from pyftpdlib.ioloop import IOLoop
from pyftpdlib.servers import FTPServer

import pc_mais

with open(os.environ["FTP_CONF"], encoding="utf8") as f:
    C = json.load(f)
RAIZES = {n: os.path.realpath(os.path.join(pc_mais.BASE, n)) for n in pc_mais.PASTAS if C["pastas"].get(n)}
LER, GRAVAR = "elr", "elradfmwMT"


class Pastas(AbstractedFS):
    def validpath(self, path):
        r = os.path.realpath(path)
        return r == os.path.realpath(pc_mais.BASE) or any(r == x or r.startswith(x + "/") for x in RAIZES.values())

    def listdir(self, path):
        l = [x for x in super().listdir(path) if not x.startswith(".") and not x.endswith(".parte")]
        return [x for x in l if x in RAIZES] if os.path.realpath(path) == os.path.realpath(pc_mais.BASE) else l


class Dono(DummyAuthorizer):
    def validate_authentication(self, username, password, handler):
        h = hashlib.scrypt(password.encode("utf8", "ignore")[:200], salt=bytes.fromhex(C["sal"]), n=16384, r=8, p=1).hex()
        if not (hmac.compare_digest(h, C["senha"]) and username == C["usuario"]):
            raise AuthenticationFailed("Usuário ou senha errados")

    def has_perm(self, username, perm, path=None):
        if path is None:
            return perm in GRAVAR
        r = os.path.realpath(path)
        for n, x in RAIZES.items():
            if r == x:
                return perm in (GRAVAR if C["pastas"][n] == "rw" else LER) and perm not in "dfr"  # a pasta em si nao sai do lugar
            if r.startswith(x + "/"):
                return perm in (GRAVAR if C["pastas"][n] == "rw" else LER)
        return perm in "el"


vivos, ultimo = {}, [time.time()]
trava = threading.Lock()


def avisa():
    with trava:
        print(json.dumps({"quem": [{"ip": h.remote_ip, "fazendo": f} for h, f in vivos.items()]}), flush=True)


class Base:
    def on_connect(self):
        if C["so_casa"] and not ipaddress.ip_address(self.remote_ip).is_private:
            self.close()

    def on_login(self, username):
        vivos[self] = "Conectado"
        ultimo[0] = time.time()
        avisa()

    def on_disconnect(self):
        vivos.pop(self, None)
        ultimo[0] = time.time()
        avisa()

    def _fez(self, que, arq):
        vivos[self] = f"{que} {os.path.basename(arq)}"
        ultimo[0] = time.time()
        avisa()

    def on_file_sent(self, arq):
        self._fez("Baixou", arq)

    def on_file_received(self, arq):
        self._fez("Enviou", arq)


class Aberto(Base, FTPHandler):
    pass


class Seguro(Base, TLS_FTPHandler):
    certfile = os.path.join(pc_mais.VAR, "pc", "cert.pem")
    keyfile = os.path.join(pc_mais.VAR, "pc", "chave.pem")
    tls_control_required = True
    tls_data_required = True


def main():
    a = Dono()
    a.add_user(C["usuario"], "", pc_mais.BASE, perm="elradfmwMT")
    H = Seguro if C["seguro"] else Aberto
    H.authorizer, H.abstracted_fs, H.passive_ports, H.banner = a, Pastas, range(50000, 50041), "Caixinha"
    H.max_login_attempts, H.auth_failed_timeout, H.use_gmt_times = 3, 4, False
    s = FTPServer(("0.0.0.0", 2121), H)
    s.max_cons, s.max_cons_per_ip = 20, 10

    def vigia():
        if C["dorme"] and not vivos and time.time() - ultimo[0] > 3600:
            print(json.dumps({"dormiu": True}), flush=True)
            s.close_all()
    IOLoop.instance().call_every(60, vigia)
    # o servico que ligou fechou: some junto
    threading.Thread(target=lambda: (sys.stdin.read(), os._exit(0)), daemon=True).start()
    s.serve_forever()


if __name__ == "__main__":
    main()
