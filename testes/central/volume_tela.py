"""Volume pedido por fora: a tela recebe em ordem, um por vez, sempre com o ultimo; o MQTT e avisado uma vez quando para. uso: volume_tela.py caminho/caixinha_bt.py"""
import ast, sys, threading, time
src = open(sys.argv[1], encoding="utf8").read(); no = next(n for n in ast.parse(src).body if isinstance(n, ast.ClassDef) and n.name == "VolumeNaTela")
foi, pub, dentro = [], [], [0, 0]
def central_acao(a, v):
    dentro[0] += 1; dentro[1] = max(dentro); time.sleep(.03); foi.append((a, v)); dentro[0] -= 1; return True
g = dict(threading=threading, in_thread=lambda f, *a: threading.Thread(target=f, args=a, daemon=True).start(), central_acao=central_acao, publish_state=lambda: pub.append(1))
exec(ast.get_source_segment(src, no), g); V = g["VolumeNaTela"]()
for x in range(0, 61, 2): V.poe(str(x)); time.sleep(.01)
time.sleep(.7); n = len(foi)
ok = foi[-1] == ("pc", "volume=60") and dentro[1] == 1 and pub == [1] and 5 < n < 31 and [int(v[7:]) for _, v in foi] == sorted(int(v[7:]) for _, v in foi)
try: V.poe("abc"); ok = False
except ValueError: pass
V.poe(150); time.sleep(.6); ok = ok and foi[-1][1] == "volume=100" and len(pub) == 2
print("ok" if ok else "FALHOU", n, foi[-1], pub)
