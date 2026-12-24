"""O servico Quiron com lampadas, tela, YT Music e alto-falante de mentira, para ver a pagina do app: servico_falso.py <pasta>"""
import os
import sys

A, D = os.path.dirname(os.path.abspath(__file__)), sys.argv[1]
sys.path[:0] = [A, os.environ.get("QUIRON_CODIGO", os.path.join(A, "../../ct/opt/quiron"))]
os.environ.update(QUIRON_SOQUETE=D + "/q.sock", QUIRON_CAIXINHA=D + "/tela.sock", DISP_SOQUETE=D + "/motor.sock", QUIRON_SAIDAS="http://127.0.0.1:9", QUIRON_BLUETOOTH="unix:path=/nao-existe", QUIRON_DADOS=D)
from casa_falsa import MotorFalso, SomFalso, TelaFalsa, YTFalso  # noqa: E402
import musica  # noqa: E402
import servico  # noqa: E402

guarda = MotorFalso(D + "/motor.sock"), TelaFalsa(D + "/tela.sock")
ym = musica.YTMusic(lambda: None, espera=2); ym.y.YTM = YTFalso().url
# microfone de mentira: a primeira vez escreve em partes ate mandarem parar; a segunda nao ouve nada
with open(D + "/dita_falsa.py", "w", encoding="utf8") as f:
    f.write("""import json, os, sys, time
d = lambda **k: print(json.dumps(k), flush=True)
m = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ja_ditou")
if os.path.exists(m):
    time.sleep(1.2); d(fim="", porque="nada"); sys.exit()
open(m, "w").close(); time.sleep(.6); d(texto="acende a luz"); time.sleep(.8); d(texto="acende a luz do quintal"); sys.stdin.readline(); d(entendendo=True); d(fim="acende a luz do quintal", porque="")
""")
servico.DITA = [sys.executable, "-B", D + "/dita_falsa.py"]
_S = servico.Servico
servico.Servico = lambda: _S(musica=ym, som=lambda *a: print("som de mentira", flush=True), aparelhos=SomFalso().aparelhos())
servico.main()
