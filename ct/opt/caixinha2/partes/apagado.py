"""Monitor desligado no botao. Para a placa ele continua ligado no cabo; quem sabe e o proprio monitor, por DDC (VCP D6: 5 = desligado no botao).

So o 5 conta: 2 a 4 e economia de energia. Quem nunca respondeu fica como sempre foi. Le fora da linha da tela e nunca fala com
o monitor da Caixinha, que e o do brilho. A lista vai para modo_tela.APAGADOS e, pelo nome, para o caixinha-bt tirar a saida de som."""
import json
import os
import threading

from ajustes import conjunto, modo_tela

ENERGIA, DESLIGADO = 0xD6, 5
NOMES = os.path.join(modo_tela.RUN, "monitores-apagados.json")


def outros():
    """{nome do Qt: EDID} dos monitores que a placa ve, menos o da Caixinha."""
    placa, eu = modo_tela.saida()
    r = {}
    for n in modo_tela.ligadas(placa, True) if eu else []:
        q = modo_tela.nome_qt(n)
        e = modo_tela.edid_cru(q) if n != eu else b""
        if len(e) >= 128:
            r[q] = e
    return r


def acha(edid):
    """O barramento I2C deste monitor, pelo EDID, ou ''."""
    import brilho
    for n in sorted(os.listdir(brilho.DIR)) if os.path.isdir(brilho.DIR) else []:
        p = os.path.join(brilho.DIR, n)
        try:
            fd = os.open(p, os.O_RDWR)
        except OSError:
            continue
        try:
            brilho._endereco(fd, 0x50)
            os.write(fd, b"\x00")
            if os.read(fd, 128) == edid[:128]:
                return p
        except OSError:
            pass
        finally:
            os.close(fd)
    return ""


def le(p):
    """O valor do D6, ou None se ele nao respondeu."""
    import brilho
    try:
        fd = os.open(p, os.O_RDWR)
    except OSError:
        return None
    try:
        brilho._endereco(fd, 0x37)
        v = brilho._ddc_le(fd, ENERGIA)
        return v[0] & 255 if v else None
    except OSError:
        return None
    finally:
        os.close(fd)


class Olho:
    def __init__(self, outros=outros, acha=acha, le=le, cada=2.0):
        self.outros, self.acha, self.le, self.cada = outros, acha, le, cada
        self.m, self.v, self._fim = {}, 0, threading.Event()      # m: {porta: [edid, barramento, buscas, leituras 5 seguidas]}
        self._poe({})

    def comeca(self):
        threading.Thread(target=self._laco, daemon=True).start()

    def _laco(self):
        while not self._fim.wait(self.cada):
            try:
                self.passo()
            except Exception as e:
                print("monitor apagado:", type(e).__name__, e, flush=True)

    def passo(self):
        agora = self.outros()
        for q in [q for q in self.m if agora.get(q) != self.m[q][0]]:      # tirou o cabo, ou e outro monitor
            del self.m[q]
        for q, e in agora.items():
            x = self.m.setdefault(q, [e, "", 0, 0])
            if not x[1] and x[2] < 5:
                x[1], x[2] = self.acha(e), x[2] + 1
            v = self.le(x[1]) if x[1] else None
            if v is not None:      # sem resposta: fica como estava
                if v != DESLIGADO and x[3] > 1:
                    print("monitor apagado:", q, "voltou, D6 =", v, flush=True)
                x[3] = x[3] + 1 if v == DESLIGADO else 0
        self._poe({q: x[0] for q, x in self.m.items() if x[3] > 1})

    def _poe(self, d):
        if self._fim.is_set() or (self.v and set(d) == modo_tela.APAGADOS):
            return
        if d:
            print("monitor apagado:", *sorted(d), flush=True)
        self._grava([conjunto.edid(e)[0] for e in d.values()])
        modo_tela.APAGADOS = frozenset(d)
        self.v += 1

    def _grava(self, nomes):
        try:
            with open(NOMES + ".tmp", "w") as f:
                json.dump(nomes, f)
            os.replace(NOMES + ".tmp", NOMES)
        except OSError:
            pass

    def fim(self):
        self._fim.set()
        self._grava([])
