"""O motor de mentira do repositorio, mais uma tomada que mede, uma cortina e um aparelho sem tipo. Arquivo "morre" na pasta: o motor cai."""
import os, threading, time
import falso, fio, motor
M = os.path.dirname(os.path.abspath(__file__))
MAIS = {"id-tomada-0001": (47680, {"1": True, "9": 0, "18": 6600, "19": 8420, "20": 1270}), "id-cortina-001": (47681, {"1": "stop", "2": 50}), "id-sensor-0001": (47683, {"1": False, "3": 25}), "id-outro-00001": (47682, {"1": False, "7": 12})}
for i, (p, d) in MAIS.items(): falso.AP[i] = falso.Ap(p, d)
antes = fio.Fio.__init__
def ini(s, a, *r):
    if a["id"] in MAIS: falso._f(s, a, *r[:2], MAIS[a["id"]][0])
    else: antes(s, a, *r[:2])
fio.Fio.__init__ = ini
class E(falso.E):
    def __init__(s, avisa):
        super().__init__(avisa); s.vistos.update({i: dict(ip="127.0.0.1", versao=3.3, produto="", quando=0) for i in MAIS})
falso.rede.Escuta = E
def olha():
    while not os.path.exists(M + "/morre"): time.sleep(.3)
    os._exit(0)
threading.Thread(target=olha, daemon=True).start()
motor.main()
