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
_S = servico.Servico
servico.Servico = lambda: _S(musica=ym, som=lambda *a: print("som de mentira", flush=True), aparelhos=SomFalso().aparelhos())
servico.main()
