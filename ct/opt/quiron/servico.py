#!/usr/bin/env python3
"""Quiron: conversa direto com a IA local e com a caixinha, sem o Home Assistant. Servico separado da tela: se cair, a tela continua.
Soquete /run/quiron/quiron.sock, linhas de JSON. Pedidos:
  {"faz": "pede", "texto": "...", "ensaio": true, "voz": "nao|gera|toca"}      {"faz": "quem", "quem": {"nome", "jeito", "faz", "regras"}}      {"faz": "audio", "pcm": "<base64>", "rate": 16000, ...}      {"faz": "olha"}      {"faz": "apaga_tropecos"}
  {"faz": "limpa"}: tira da tela o que ja foi respondido      {"faz": "dita"}: ouve o microfone e so escreve (dita.py)      {"faz": "para_dita", "larga": true}: larga = joga fora o que ouviu
Resposta, a cada mudanca: {"estado": {"pecas": {...}, "pedidos": [...]}}. Os pedidos ficam so na memoria."""
import base64
import json
import os
import queue
import socket
import subprocess
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lugares  # noqa: E402
import luzes  # noqa: E402
import modelo  # noqa: E402
import quem  # noqa: E402
import wyoming  # noqa: E402
from agir import Agir, caixinha  # noqa: E402
from memoria import Memoria  # noqa: E402
from musica import YTMusic  # noqa: E402
from tropecos import Tropecos  # noqa: E402
from pedido import Conversa  # noqa: E402

DITA = [os.environ.get("QUIRON_DITA_PYTHON", "/opt/voz/lva/.venv/bin/python"), "-B", os.path.join(os.path.dirname(os.path.abspath(__file__)), "dita.py")]
GUARDA, LINHA, SEGUNDOS = 12, 1_600_000, 30      # pedidos lembrados, bytes por linha, audio mais longo


def toca_som(rate, pcm):
    subprocess.run(["pw-play", "--raw", f"--rate={rate}", "--channels=1", "--format=s16", "-"], input=pcm, timeout=60, check=False)


class Servico:
    def __init__(self, tela=caixinha, musica=None, som=toca_som, aparelhos=None):
        self.trava, self.ouvintes, self.pedidos, self.n = threading.RLock(), [], [], 0
        self.pecas = {k: None for k in ("ouvir", "entender", "pensar", "falar", "tela", "luzes", "musica")}
        self.modelo, self.fila, self.olha = "", queue.Queue(3), threading.Event()
        self.ditado, self.ouvindo, self.dono = {"vez": 0, "fase": "", "texto": "", "porque": ""}, None, None      # ouvindo: o programa dita.py, se aberto. dono: a ligacao de quem pediu
        self.motor = luzes.Motor(self.olha.set)
        self.musica = musica or YTMusic(lambda: tela("abrir_minimizado", "ytmusic"))
        self.conversa = Conversa(Agir(tela, self.musica, self.motor, aparelhos), lambda p: self.avisa(), som)
        self.conversa.agir.memoria = Memoria(os.path.join(os.path.dirname(quem._onde()), "memoria.json"))
        self.conversa.tropecos = Tropecos(os.path.join(os.path.dirname(quem._onde()), "tropecos.json"))
        self.conversa.quem, self.guardou = quem.le(), [0, True]      # guardou: quantas vezes tentou, e se a ultima deu certo

    def comeca(self):
        self.motor.comeca()
        for f in (self._trabalha, self._vigia, self._vence):
            threading.Thread(target=f, daemon=True).start()

    def _vence(self):
        while True:
            self.conversa.agir.memoria.vence(); self.conversa.tropecos.vence(); time.sleep(3600)

    # -- o que os outros veem
    def estado(self):
        with self.trava:
            return {"pecas": self.pecas, "modelo": self.modelo, "quem": self.conversa.quem, "guardou": self.guardou, "ditado": self.ditado, "tropecos": self.conversa.tropecos.lista[:-31:-1], "luzes": [{k: l[k] for k in ("rotulo", "acesa", "ligado")} for l in self.motor.lista()],
                    "pedidos": [{k: v for k, v in p.items() if k not in ("pcm", "rate") and (k != "cartao" or p is self.pedidos[-1])} for p in self.pedidos]}      # o cartao so interessa na hora de responder

    def avisa(self):
        with self.trava:
            m = (json.dumps({"estado": self.estado()}, ensure_ascii=False) + "\n").encode()
            for s in list(self.ouvintes):
                try:
                    s.sendall(m)
                except OSError:
                    self.ouvintes.remove(s)
                    s.close()

    # -- estado das pecas: so olha enquanto alguem esta com o app aberto
    def _vigia(self):
        while True:
            self.olha.wait(30 if self.ouvintes else None); self.olha.clear()
            v = wyoming.tem()
            try:
                self.modelo, v["pensar"] = modelo.na_placa(), True
            except (OSError, ValueError, KeyError):
                self.modelo, v["pensar"] = "", False
            try:
                with socket.socket(socket.AF_UNIX) as s:
                    s.settimeout(2); s.connect(lugares.CAIXINHA); s.sendall(b"acoes"); v["tela"] = bool(s.recv(100))
            except OSError:
                v["tela"] = False
            with self.trava:
                self.pecas = {**v, "entender": True, "luzes": self.motor.vivo, "musica": self.musica.vivo()}
            self.avisa()

    # -- pedidos, um por vez
    def _dita(self, dono):
        """Uma pessoa por vez. O programa morre junto com a ligacao de quem pediu: com o app fechado ninguem ouve."""
        with self.trava:
            if self.ouvindo:
                return
            vez = self.ditado["vez"] + 1
            self.ditado, self.dono = {"vez": vez, "fase": "ouvindo", "texto": "", "porque": ""}, dono
            try:
                p = self.ouvindo = subprocess.Popen(DITA, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf8")
            except OSError as e:
                print("dita", type(e).__name__, flush=True)
                self.ditado.update(fase="fim", porque="mic")
                return self.avisa()
        self.avisa()
        threading.Thread(target=self._le_dita, args=(p, vez), daemon=True).start()

    def _le_dita(self, p, vez):
        def poe(**k):
            with self.trava:
                if self.ditado["vez"] != vez or self.ditado["fase"] == "fim":
                    return
                self.ditado = {**self.ditado, **k}
            self.avisa()
        for l in p.stdout:
            try:
                d = json.loads(l)
            except ValueError:
                continue
            if "fim" in d:
                poe(fase="fim", texto=str(d["fim"]), porque=str(d.get("porque") or "")); break
            poe(**({"fase": "entendendo"} if d.get("entendendo") else {"texto": str(d.get("texto") or "")}))
        p.kill(); p.wait(); p.stdin.close(); p.stdout.close()
        with self.trava:
            if self.ouvindo is p:
                self.ouvindo = self.dono = None
        poe(fase="fim", porque="mic")      # caiu sem dizer o fim

    def _para_dita(self, larga):
        with self.trava:
            p = self.ouvindo
            if not p:
                return
            if larga:
                self.ditado = {**self.ditado, "fase": "fim", "texto": "", "porque": "largou"}
                self.ouvindo = self.dono = None
                p.kill()
            else:
                try:
                    p.stdin.write("\n"); p.stdin.flush()
                except (OSError, ValueError):
                    pass
        self.avisa()

    def recebe(self, m, dono=None):
        o = m.get("faz")
        if o == "olha":
            return self.olha.set()
        if o == "dita":
            return self._dita(dono)
        if o == "para_dita":
            return self._para_dita(bool(m.get("larga")))
        if o == "limpa":
            with self.trava:
                self.pedidos = [p for p in self.pedidos if p["fase"] != "pronto"]
            return self.avisa()
        if o == "quem":
            with self.trava:
                try:
                    self.conversa.quem, deu = quem.guarda({**self.conversa.quem, **m["quem"]}), True
                except (OSError, ValueError, KeyError, TypeError) as e:
                    print("quem", type(e).__name__, flush=True); deu = False
                self.guardou = [self.guardou[0] + 1, deu]
            return self.avisa()
        if o == "apaga_tropecos":
            self.conversa.tropecos.apaga()
            return self.avisa()
        if o not in ("pede", "audio"):
            return
        p = {"origem": m.get("origem", "") if m.get("origem", "") in ("", "app", "microfone", "alexa") else "?", "ensaio": m.get("ensaio") is not False, "voz": m.get("voz") if m.get("voz") in ("gera", "toca") else "nao", "audio": o == "audio"}      # sem dizer nada, e ensaio
        if isinstance(m.get("conversa"), str) and m["conversa"]:      # separa o assunto e as perguntas dentro da mesma origem (cada sessao da Alexa)
            p["conversa"] = m["conversa"][:40]
        if o == "pede":
            p["texto"] = str(m.get("texto") or "")[:400]
            if isinstance(m.get("marca"), str):      # veio do microfone (satelite.py): ele ja ouviu e vai falar
                p.update(marca=m["marca"][:40], ouvido=m["ouvir"] if type(m.get("ouvir")) is int else 0)
        else:
            rate = m.get("rate", 16000)
            if rate not in (16000, 22050, 44100, 48000):
                return
            pcm = base64.b64decode(m.get("pcm") or "", validate=True)
            p.update(pcm=pcm[:rate * 2 * SEGUNDOS // 2 * 2], rate=rate, texto="")
            if not p["pcm"]:
                return
        with self.trava:
            self.n += 1
            p.update(id=self.n, fase="espera")
            try:
                self.fila.put_nowait(p)
            except queue.Full:
                p.update(fase="pronto", resposta="Ainda estou no pedido anterior.", erro="fila cheia", tempos={}, feito=[], via="")
                p.pop("pcm", None)
            self.pedidos = [*self.pedidos, p][-GUARDA:]
        self.avisa()

    def _trabalha(self):
        while True:
            p = self.fila.get()
            try:
                self.conversa.atende(p)
            except Exception as e:      # um pedido torto nao derruba o servico
                print("pedido", type(e).__name__, flush=True)
                p.update(fase="pronto", resposta="Algo deu errado aqui dentro.", erro=type(e).__name__)
                self.avisa()

    def atende(self, s):
        with self.trava:
            s.settimeout(5)
            try:
                s.sendall((json.dumps({"estado": self.estado()}, ensure_ascii=False) + "\n").encode())
            except OSError:
                return s.close()
            self.ouvintes.append(s)
        self.olha.set()
        b = b""
        while True:
            try:
                d = s.recv(65536)
            except TimeoutError:
                continue
            except OSError:
                break
            b += d
            if not d or len(b) > LINHA:
                break
            *ls, b = b.split(b"\n")
            for x in ls:
                try:
                    self.recebe(json.loads(x), s)
                except Exception as e:
                    print("linha", type(e).__name__, flush=True)
        with self.trava:
            if s in self.ouvintes:
                self.ouvintes.remove(s)
            if self.ouvindo and self.dono is s:
                self._para_dita(True)
        s.close()


def main():
    os.umask(0o077)
    v = Servico()
    v.comeca()
    try:
        os.unlink(lugares.SOQUETE)
    except FileNotFoundError:
        pass
    p = socket.socket(socket.AF_UNIX)
    p.bind(lugares.SOQUETE); p.listen(8)
    print("quiron pronto", flush=True)
    while True:
        threading.Thread(target=v.atende, args=(p.accept()[0],), daemon=True).start()


if __name__ == "__main__":
    main()
