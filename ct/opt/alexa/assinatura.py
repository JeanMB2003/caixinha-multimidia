"""So a Amazon pode falar com a porta da Alexa: cada pedido vem assinado. Confere como a Amazon manda, com o programa openssl."""
import base64
import binascii
import os
import posixpath
import re
import subprocess
import tempfile
import threading
import time
import urllib.parse
import urllib.request

DONO, VALE, BUSCAS = "echo-api.amazon.com", 3600, 6      # nome no certificado; segundos na memoria; certificados novos por minuto
RAIZ = os.environ.get("ALEXA_RAIZ", "")      # so nos testes: uma autoridade de mentira


class Falsa(Exception):
    pass


def endereco(u):
    """O certificado so pode vir da pasta da Amazon."""
    try:
        x = urllib.parse.urlsplit(u)
        c = posixpath.normpath(x.path)
        ok = x.scheme.lower() == "https" and (x.hostname or "") == "s3.amazonaws.com" and x.port in (None, 443) and c.startswith("/echo.api/") and not (x.username or x.query or x.fragment) and "%" not in c and "\\" not in c
    except ValueError:
        ok = False
    if not ok:
        raise Falsa("endereco do certificado")
    return "https://s3.amazonaws.com" + c


def _busca(u):
    with urllib.request.urlopen(u, timeout=3) as r:
        return r.read(65536).decode("ascii")


def _openssl(*a, entra=None):
    return subprocess.run(["openssl", *a], input=entra, capture_output=True, timeout=5)


class Confere:
    def __init__(self, busca=_busca):
        self.busca, self.sabidos, self.novos, self.trava = busca, {}, [], threading.Lock()

    def _chave(self, u):
        with self.trava:
            agora = time.monotonic()
            c = self.sabidos.get(u)
            if c and agora - c[0] < VALE:
                return c[1]
            self.novos = [t for t in self.novos if agora - t < 60]
            if len(self.novos) >= BUSCAS:
                raise Falsa("certificados demais")
            self.novos.append(agora)
            try:
                certs = re.findall(r"-----BEGIN CERTIFICATE-----.+?-----END CERTIFICATE-----", self.busca(u), re.S)
            except (OSError, ValueError):
                raise Falsa("certificado nao veio") from None
            if not certs:
                raise Falsa("certificado vazio")
            with tempfile.TemporaryDirectory() as d:
                a, b = os.path.join(d, "a.pem"), os.path.join(d, "b.pem")
                for p, t in ((a, certs[0]), (b, "\n".join(certs[1:]) or certs[0])):
                    with open(p, "w", encoding="ascii") as f:
                        f.write(t + "\n")
                raiz = ["-CAfile", RAIZ, "-no-CApath"] if RAIZ else []
                if _openssl("verify", *raiz, "-verify_hostname", DONO, "-untrusted", b, a).returncode:
                    raise Falsa("certificado nao confere")
                chave = _openssl("x509", "-in", a, "-noout", "-pubkey").stdout
            self.sabidos = {u: (agora, chave)}
            return chave

    def __call__(self, corpo, url, assinatura):
        try:
            s = base64.b64decode(assinatura or "", validate=True)
        except (binascii.Error, ValueError):
            s = b""
        if not s:
            raise Falsa("sem assinatura")
        chave = self._chave(endereco(url or ""))
        with tempfile.TemporaryDirectory() as d:
            k, a = os.path.join(d, "k"), os.path.join(d, "s")
            for p, b in ((k, chave), (a, s)):
                with open(p, "wb") as f:
                    f.write(b)
            if _openssl("dgst", "-sha256", "-verify", k, "-signature", a, entra=corpo).returncode:
                raise Falsa("assinatura nao confere")
