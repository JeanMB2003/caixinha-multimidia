"""Ligacao com o servico Quiron da caixinha (soquete Unix) e o comodo de cada Echo.
A frase vai inteira e a resposta volta como veio: a inteligencia, a memoria da conversa e a lista do que a Alexa pode acionar ficam no Quiron."""
import collections
import hashlib
import json
import os
import socket
import threading
import unicodedata

SOQUETE = os.environ.get("QUIRON_SOQUETE", "/run/quiron/quiron.sock")
DURA, GUARDA = 40, 8      # segundos que um pedido lento ainda e esperado; pedidos lembrados
PROIBIDAS = ("abre as câmeras", "recarrega a tela", "conecta a soundbar")      # ensaiadas a cada Quiron que inicia: se ele aceitar uma, a Alexa nao manda nada


def plano(s):
    """Sem acento, em minuscula e do mesmo tamanho."""
    return "".join(unicodedata.normalize("NFD", c)[0] for c in s.lower())


class Pedido:
    def __init__(self):
        self.marca, self.resposta, self.pergunta, self.conversa, self._pronto = "alexa-" + os.urandom(6).hex(), None, False, False, threading.Event()

    def espera(self, s):
        return self._pronto.wait(max(0, s))


class SemTrava(OSError):
    pass


class Quiron:
    def __init__(self, age=False):
        self.age, self.lembra, self.conferido, self.vez = age, collections.OrderedDict(), None, threading.Lock()

    def pede(self, texto, conversa=""):
        """conversa: numero da conversa, para o Quiron lembrar das falas anteriores so dela."""
        p = Pedido()
        self.lembra[p.marca] = p
        while len(self.lembra) > GUARDA:
            self.lembra.popitem(last=False)
        threading.Thread(target=self._vai, args=(p, texto, conversa), daemon=True).start()
        return p

    def antigo(self, marca):
        return self.lembra.get(marca)

    def _um(self, texto, conversa, valendo=False):
        """Um pedido do comeco ao fim."""
        marca = "alexa-" + os.urandom(6).hex()
        with socket.socket(socket.AF_UNIX) as s:
            s.settimeout(DURA); s.connect(SOQUETE)
            s.sendall((json.dumps({"faz": "pede", "texto": texto, "ensaio": not valendo, "marca": marca, "origem": "alexa", "conversa": conversa}, ensure_ascii=False) + "\n").encode())
            with s.makefile(encoding="utf8") as f:
                for l in f:
                    x = next((x for x in json.loads(l).get("estado", {}).get("pedidos", []) if x.get("marca") == marca), None)
                    if x and x.get("fase") == "pronto":
                        return x
        raise OSError("o Quiron fechou a conversa")

    def _confere(self):
        """O Quiron que esta no ar separa a Alexa do resto? Pergunta uma vez a cada inicio dele, e so em ensaio."""
        with self.vez:
            e = os.stat(SOQUETE)
            qual = e.st_ino, e.st_mtime_ns
            if self.conferido == qual:
                return
            for f in PROIBIDAS:
                x = self._um(f, "trava")
                if x.get("origem") != "alexa" or x.get("feito") or x.get("pergunta") or x.get("erro"):
                    raise SemTrava("o Quiron nao barra a Alexa")
            self.conferido = qual

    def _vai(self, p, texto, conversa):
        try:
            self._confere()
            x = self._um(texto, conversa, self.age)
            p.pergunta, p.conversa = bool(x.get("pergunta")), not x.get("feito")      # so respondeu: a pessoa pode querer insistir
            p.resposta = x.get("resposta") or "Feito."
        except (OSError, ValueError) as e:
            print("quiron", type(e).__name__, flush=True)
        finally:
            p._pronto.set()


class Comodos:
    """Echo -> comodo. O numero do Echo nao e guardado, so um resumo dele."""
    def __init__(self, arq):
        self.arq, self.trava = arq, threading.Lock()
        try:
            with open(arq, encoding="utf8") as f:
                self.d = json.load(f)
        except (OSError, ValueError):
            self.d = {}

    @staticmethod
    def _k(eco):
        return hashlib.sha256(eco.encode()).hexdigest()[:16]

    def de(self, eco):
        return self.d.get(self._k(eco), "") if eco else ""

    def poe(self, eco, onde):
        with self.trava:
            self.d[self._k(eco)] = onde
            with open(self.arq + ".tmp", "w", encoding="utf8") as f:
                json.dump(self.d, f, ensure_ascii=False)
            os.replace(self.arq + ".tmp", self.arq)
