"""Quem pode entrar na Caixinha Web: um PIN (arquivo entregue pelo systemd) ou o codigo que aparece na tela da caixinha.

O codigo e o mesmo pareamento do app do Windows (caixinha-bt/pc.py, porta 8098): aqui so se confere e devolve a chave.
Cada navegador recebe uma sessao propria num cookie; no disco fica so o resumo (sha256) dela.
"""
import hashlib
import hmac
import json
import os
import re
import secrets
import ssl
import threading
import time
import urllib.error
import urllib.request

PC = os.environ.get("CXWEB_PC", "https://127.0.0.1:8098")
DIAS = 90
MAX_SESSOES = 30
ERROS_IP, ESPERA_IP = 5, 300          # 5 erros do mesmo aparelho: espera 5 min
ERROS_TODOS, JANELA = 40, 3600        # e nao mais que 40 por hora, venham de onde vierem


class Entrada:
    def __init__(self, pin, pasta):
        self.pin, self.arq = pin.strip(), os.path.join(pasta, "sessoes.json")
        self.trava, self.erros, self.pediu = threading.Lock(), [], 0
        try:
            with open(self.arq, encoding="utf8") as f:
                self.sess = json.load(f)
        except (OSError, ValueError):
            self.sess = {}

    def _salva(self):
        with open(os.open(self.arq + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf8") as f:
            json.dump(self.sess, f, ensure_ascii=False)
        os.replace(self.arq + ".tmp", self.arq)

    @staticmethod
    def _h(chave):
        return hashlib.sha256(chave.encode()).hexdigest()

    # ---- sessoes
    def dono(self, chave):
        """O numero da sessao, ou None. Guarda no disco no maximo uma vez por dia por aparelho."""
        if not chave:
            return None
        h, agora = self._h(chave), time.time()
        with self.trava:
            s = self.sess.get(h)
            if not s:
                return None
            if agora - s["visto"] > DIAS * 86400:
                del self.sess[h]
                self._salva()
                return None
            if agora - s["visto"] > 86400:
                s["visto"] = int(agora)
                self._salva()
        return h

    def _nova(self, nome):
        chave = secrets.token_urlsafe(32)
        with self.trava:
            for velho in sorted(self.sess, key=lambda k: self.sess[k]["visto"])[:max(0, len(self.sess) - MAX_SESSOES + 1)]:
                del self.sess[velho]
            self.sess[self._h(chave)] = {"nome": nome, "visto": int(time.time())}
            self._salva()
        print(f"[entrada] entrou: {nome}", flush=True)
        return chave

    def sai(self, h, todos=False):
        with self.trava:
            self.sess = {} if todos else {k: v for k, v in self.sess.items() if k != h}
            self._salva()

    # ---- tentativas
    def espera(self, ip):
        """Segundos que faltam para esse aparelho poder tentar de novo (0 = ja pode)."""
        agora = time.time()
        with self.trava:
            self.erros = [e for e in self.erros if agora - e[0] < JANELA]
            dele = [t for t, q in self.erros if q == ip and agora - t < ESPERA_IP]
            if len(dele) >= ERROS_IP:
                return int(ESPERA_IP - (agora - dele[-1])) + 1
            return int(JANELA - (agora - self.erros[0][0])) + 1 if len(self.erros) >= ERROS_TODOS else 0

    def _errou(self, ip):
        with self.trava:
            self.erros.append((time.time(), ip))
        print(f"[entrada] codigo errado de {ip}", flush=True)

    def entra(self, d, ip, nome):
        """(situacao, resposta, chave). d = {"pin": "..."} ou {"codigo": "..."}."""
        falta = self.espera(ip)
        if falta:
            return 429, {"erro": f"Muitas tentativas. Espere {max(1, round(falta / 60))} min."}, None
        pin, cod = str(d.get("pin") or "").strip(), str(d.get("codigo") or "").strip()
        if pin and self.pin and hmac.compare_digest(pin.encode(), self.pin.encode()):
            return 200, {"ok": True}, self._nova(nome)
        if not pin and re.fullmatch(r"\d{6}", cod):
            s, r = self._pc("/pc/parear", {"codigo": cod, "nome": "Caixinha Web"})
            if s == 200 and r.get("chave"):
                self._pc("/pc/sair", {}, r["chave"])       # so queria a confirmacao: esta pagina nao vira um PC pareado
                return 200, {"ok": True}, self._nova(nome)
            if s != 403:
                return 502, {"erro": "A caixinha não respondeu"}, None
        self._errou(ip)
        return 403, {"erro": "Código errado ou vencido" if cod else "PIN errado"}, None

    def pede_codigo(self, ip):
        if self.espera(ip) or time.time() - self.pediu < 20:
            return 429, {"erro": "Espere alguns segundos e tente de novo"}
        self.pediu = time.time()
        s, r = self._pc("/pc/codigo", {"nome": "Caixinha Web"})
        return (200, {"ok": True}) if s == 200 else (s if s == 429 else 502, {"erro": r.get("erro") or "A caixinha não respondeu"})

    @staticmethod
    def _pc(rota, d, chave=""):
        ctx = ssl.create_default_context()
        ctx.check_hostname, ctx.verify_mode = False, ssl.CERT_NONE      # certificado proprio, dentro da mesma maquina
        r = urllib.request.Request(PC + rota, json.dumps(d).encode(), {"Content-Type": "application/json", **({"Authorization": "Bearer " + chave} if chave else {})})
        try:
            with urllib.request.urlopen(r, timeout=6, context=ctx if PC.startswith("https") else None) as f:
                return f.status, json.load(f)
        except urllib.error.HTTPError as e:
            try:
                return e.code, json.load(e)
            except ValueError:
                return e.code, {}
        except (OSError, ValueError):
            return 0, {}
