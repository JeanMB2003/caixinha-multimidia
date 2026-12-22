"""Pede capas e duracoes ao espia.py, um arquivo por vez, e guarda o que ele achou."""
import hashlib
import json
import os
import subprocess
import sys
import threading

AQUI = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache"), "caixinha", "capas")


class Capas:
    def __init__(self, pronto):
        """pronto(ficha) sai da outra linha."""
        self.pronto, self.tem, self.fila, self.pedidos = pronto, {}, [], set()
        self.ha = threading.Condition()
        self.linha = None
        os.makedirs(CACHE, mode=0o700, exist_ok=True)

    def _chave(self, p):
        st = os.stat(p)
        return hashlib.sha1(f"{p}|{st.st_mtime_ns}|{st.st_size}".encode(), usedforsecurity=False).hexdigest()

    def pede(self, p, na_frente=True):
        """O que ja se sabe do arquivo, ou None (e a resposta chega por pronto)."""
        if p in self.tem:
            return self.tem[p]
        with self.ha:
            if p not in self.pedidos:
                self.pedidos.add(p)
                self.fila.insert(0, p) if na_frente else self.fila.append(p)
                if not self.linha:
                    self.linha = threading.Thread(target=self._roda, daemon=True)
                    self.linha.start()
                self.ha.notify()
        return None

    def esquece(self, p):
        self.tem.pop(p, None)
        self.pedidos.discard(p)

    def _espia(self, proc, p, img):
        if not proc or proc.poll() is not None:
            proc = subprocess.Popen([sys.executable, f"{AQUI}/espia.py"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                                    env={k: v for k, v in os.environ.items() if not k.startswith("QT_")}, preexec_fn=lambda: os.nice(15))
        rel = threading.Timer(25, proc.kill)
        rel.start()
        try:
            proc.stdin.write(json.dumps({"p": p, "img": img}) + "\n")
            proc.stdin.flush()
            l = proc.stdout.readline()
        except OSError:
            l = ""
        finally:
            rel.cancel()
        return proc, json.loads(l) if l.strip() else {"p": p, "d": 0, "erro": True}

    def _roda(self):
        proc = None
        while True:
            with self.ha:
                while not self.fila:
                    if not self.ha.wait(20):      # sem pedido por um tempo: libera a memoria do espia
                        break
                p = self.fila.pop(0) if self.fila else None
            if p is None:
                if proc:
                    proc.stdin.close()
                    proc.wait()
                    proc = None
                with self.ha:
                    while not self.fila:
                        self.ha.wait()
                continue
            try:
                c = os.path.join(CACHE, self._chave(p))
                try:
                    with open(c + ".json") as f:
                        r = json.load(f)
                except (OSError, ValueError):
                    proc, r = self._espia(proc, p, c + ".jpg")
                    with open(c + ".json", "w") as f:
                        json.dump(r, f)
                r["p"] = p
            except OSError:
                r = {"p": p, "d": 0, "erro": True}
            self.tem[p] = r
            self.pronto(r)
