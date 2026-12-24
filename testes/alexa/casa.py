"""O Quiron de verdade com a casa de mentira, anotando em <pasta>/ordens tudo o que ele mandou fazer: casa.py <pasta> <raiz do repositorio do Quiron>"""
import json
import os
import sys

D, R = sys.argv[1:3]
sys.path[:0] = [R + "/testes/quiron", R + "/ct/opt/quiron"]
os.environ.update(QUIRON_SOQUETE=D + "/q.sock", QUIRON_CAIXINHA=D + "/tela.sock", DISP_SOQUETE=D + "/motor.sock", QUIRON_SAIDAS="http://127.0.0.1:9", QUIRON_BLUETOOTH="unix:path=/nao-existe", QUIRON_DADOS=D)
from casa_falsa import MotorFalso, SomFalso, TelaFalsa, YTFalso  # noqa: E402
import modelo  # noqa: E402
import musica  # noqa: E402
import pedido  # noqa: E402
import servico  # noqa: E402


class Diario(list):
    def __init__(self, quem):
        super().__init__(); self.quem = quem

    def append(self, x):
        super().append(x)
        with open(D + "/ordens", "a", encoding="utf8") as f:
            f.write(json.dumps([self.quem, x], ensure_ascii=False) + "\n")


def pensa(dito, luzes, *a, **k):
    """IA de mentira. "maluca" troca de ideia: ensaia luz e, na segunda vez, quer fotografar a tela."""
    pensa.n = getattr(pensa, "n", 0) + 1
    luz, foto = ("luz", {"nome": "spot da sala", "ligar": True}), ("ajustar", {"o_que": "foto_da_tela"})
    c = [foto] if "retrato" in dito else [luz] if "escuro" in dito else [luz if pensa.n % 2 else foto] if "maluca" in dito else []
    return {"chamadas": c, "texto": "" if c else "Era uma vez uma lâmpada."}


motor, tela, som, yt = MotorFalso(D + "/motor.sock"), TelaFalsa(D + "/tela.sock"), SomFalso(), YTFalso()
motor.ordens, tela.ordens, som.ordens, yt.tocou = Diario("motor"), Diario("tela"), Diario("som"), Diario("yt")
if os.environ.get("ALEXA_CAMERA") == "1":
    motor.poe_camera()
IA = os.environ.get("ALEXA_IA") == "1"      # a IA de verdade, com a casa ainda de mentira
if not IA:
    modelo.pensa = pedido.modelo.pensa = pensa
ym = musica.YTMusic(lambda: None, espera=2); ym.y.YTM = yt.url
_S = servico.Servico


def S():
    s = _S(musica=ym, som=lambda *a: None, aparelhos=som.aparelhos()); s.conversa.pensa = s.conversa.pensa if IA else pensa
    return s


servico.Servico = S
servico.main()
