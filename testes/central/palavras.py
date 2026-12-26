"""A faixa da voz acende palavra por palavra, na hora de cada uma. Le o estado e a posicao como na caixinha, de arquivos de mentira. Tela virtual, sem IA e sem som."""
import builtins, json, re, time
from partes import voz

T = "Em Curitiba faz sol agora. A máxima hoje é de trinta graus, e à noite pode chover um pouco."
P = T.split(); TEMPOS = [round(.4 + .3 * n, 2) for n in range(len(P))]
A = {"e": {"estado": "parado"}, "p": {}}
class _Arq:
    def __init__(self, d): self.d = d
    def read(self): return json.dumps(self.d)
def _abre(n, *a, **k):      # pelo nome: a copia de teste troca a pasta /run/voz
    f = {"estado.json": "e", "posicao.json": "p"}.get(str(n).rsplit("/", 1)[-1])
    return _Arq(A[f]) if f else builtins.open(n, *a, **k)
voz.open = _abre


def passos(r):
    k = next(x for x in r.todos(r.win.contentItem()) if all(x.property(p) is not None for p in ("cartao", "procura", "leu", "fica"))); r.dv = k
    A["e"] = {"estado": "respondendo", "fala": "como está o tempo", "resposta": T, "tempos": TEMPOS, "em": time.time(), "antiga": "", "nome": "Quíron"}; yield 1
    vistos = []
    def anota():
        m = re.search(r"#ffffff'>([^<]*)<", k.property("texto"), re.I)
        if m and (not vistos or vistos[-1][0] != m[1]): vistos.append((m[1], time.monotonic() - t0))
    k.textoChanged.connect(anota); t0 = time.monotonic(); alt = set()
    for n in range(int((TEMPOS[-1] + .5) / .2)):
        A["p"] = {"url": "http://x/tts_proxy/1.wav", "pos": time.monotonic() - t0, "em": time.monotonic()}; yield .2
        alt.add(round(k.height()))
        if n in (8, 16): r.foto(f"palavra-{n}")
    r.v("uma palavra de cada vez, todas e na ordem", [p for p, _ in vistos] == P, [p for p, _ in vistos])
    d = [t - q for (_, t), q in zip(vistos, TEMPOS)]
    r.v("cada uma na sua hora", max(abs(x) for x in d) < .16, [round(x, 2) for x in d]); r.v("       diferenca media de %d ms" % (1000 * sum(d) / len(d)), True)
    r.v("a faixa nao muda de tamanho no meio", len(alt) == 1, alt)
    x = k.property("texto"); r.v("o texto continua inteiro", re.sub(r"<[^>]+>", "", x) == T, x)
    A["e"] = {"estado": "parado", "em": time.time()}; yield 1.5; r.v("fecha", not k.property("aberto"))
