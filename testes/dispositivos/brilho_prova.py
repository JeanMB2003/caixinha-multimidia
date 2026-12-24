"""Dois pedidos seguidos a lampada, antes de ela contar que obedeceu ao primeiro: o segundo tem de contar com ele. Roda em qualquer lugar, sem rede."""
import os
import sys
import tempfile
import time

A = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(A, "../../ct/opt/dispositivos")); sys.dont_write_bytecode = True
os.environ["DISP_DADOS"] = tempfile.mkdtemp()
for n in ("tinytuya", "conta", "rede"):
    sys.modules[n] = type(sys)(n)
sys.modules["rede"].Escuta = type("E", (), {"__init__": lambda s, a: None, "vistos": {}})
import fio  # noqa: E402
import motor  # noqa: E402

fio.Fio._laco = lambda s: None      # sem ligacao: a prova faz o papel da lampada
ruim = 0
COR, AZUL = {"20": True, "21": "colour", "22": 800, "23": 500, "24": "00f003e803e8"}, "00f003e8012c"


def v(n, ok, x=""):
    global ruim
    ruim += not ok; print("ok    " if ok else "FALHOU", n, "" if ok else x)


def nova(vals):
    m = motor.Motor(); m.meus["r"] = {"id": "x", "chave": "k", "nome": "Quarto", "categoria": "dj", "produto": "", "tipo": "lam", "teclas": {}}
    f = m.fios["r"] = fio.Fio(m.meus["r"], lambda: None, lambda f, q: None); f.vals, f.ligado = dict(vals), True
    return m, f


def pede(m, f, dp, x):
    """Manda e devolve o que sairia pela rede."""
    m.p_manda("r", dp, x); return f._tira()


m, f = nova(COR)
v("na cor, o brilho muda a forca da cor", pede(m, f, "22", 30) == {"20": True, "24": AZUL})
m, f = nova(COR); pede(m, f, "23", 40); r = pede(m, f, "22", 30)
v("da cor para o branco e brilho em seguida: vai pelo branco", r == {"20": True, "22": 300}, r)
f._junta({"dps": {"21": "colour"}}); r = pede(m, f, "22", 50)
v("um aviso atrasado da lampada nao desfaz o pedido", r == {"20": True, "22": 500}, r)
f._junta({"dps": {"21": "white", "23": 400}}); f._junta({"dps": {"21": "colour", "24": COR["24"]}}); r = pede(m, f, "22", 30)
v("confirmou, e depois alguem pos cor por fora: vale o que ela diz", r == {"20": True, "24": AZUL}, r)
m, f = nova({**COR, "21": "white"}); pede(m, f, "24", 0); r = pede(m, f, "22", 50)
v("do branco para o vermelho e brilho em seguida: fica vermelho", r and "22" not in r and r["24"].startswith("0000"), r)
m, f = nova(COR); pede(m, f, "23", 40); t = fio.time.monotonic
fio.time = type("T", (), {"monotonic": staticmethod(lambda: t() + 5), "sleep": time.sleep}); r = pede(m, f, "22", 30); fio.time = time
v("nao obedeceu em 4 s: volta a valer o que ela diz", r == {"20": True, "24": AZUL}, r)
m, f = nova(COR); m.p_manda("r", "23", 40); m.p_manda("r", "22", 30); r = f._tira()
v("os dois juntos num envio so", r == {"20": True, "21": "white", "23": 400, "22": 300}, r)
print("falhas", ruim); sys.exit(bool(ruim))
