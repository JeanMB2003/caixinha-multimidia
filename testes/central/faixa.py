"""A faixa da voz fechando: resposta comprida (tela toda), curta, com cartao, X no meio da fala, pergunta nova durante o fechar. Mede cada quadro. Tela virtual, sem IA e sem som."""
import os, time
os.environ["QSG_FIXED_ANIMATION_STEP"] = "1"      # cada quadro vale 16 ms: a sequencia nao depende da pressa da maquina
from partes import voz

A = {"d": {"estado": "parado"}, "calou": 0}
voz.estado = lambda: {"estado": "parado", "fala": "", "resposta": "", "em": 0, "i": -1, "etapa": "", "aviso": {}, "cartao": {}, **A["d"]}
def cala(): A["calou"] += 1; time.sleep(.6); A["d"] = {**A["d"], "estado": "parado", "etapa": "", "aviso": {}}      # como a ponte: o "parado" chega um pouco depois do X
voz.cala = cala
L = "A luz do sol parece branca, mas é feita de todas as cores juntas. Quando ela entra no ar, bate em pedacinhos muito pequenos. A cor azul se espalha para todo lado mais do que as outras. Por isso, para onde você olhar no céu, chega luz azul nos seus olhos. No fim da tarde a luz atravessa mais ar, o azul fica pelo caminho e sobra o laranja."
C = "Agora são três e meia da tarde."
D = lambda n: {"nome": n, "desenho": "sol", "min": 17, "max": 28, "chuva": 10, "ceu": "Sol"}
SEM = {"tipo": "semana", "cidade": "Curitiba", "dia": 0, "agora": {"graus": 24, "ceu": "Sol", "desenho": "sol"}, "dias": [D(x) for x in ("Hoje", "Quinta", "Sexta", "Sábado")]}


def passos(r):
    k = next(x for x in r.todos(r.win.contentItem()) if all(x.property(p) is not None for p in ("cartao", "procura", "leu", "fica")))
    H = k.parentItem().height(); luz = next(x for x in r.todos(k) if x.property("larg") is not None); g = {"l": None, "f": None}; r.dv = k
    def anota(): g["l"] is not None and g["l"].append((k.y(), k.height(), k.property("texto"), k.property("titulo"), luz.isVisible() and luz.opacity() > .9))
    def fotografa(n): anota(); r.foto(n); anota()      # a foto tambem desenha, e anda um quadro: sem anotar, pareceria um salto
    def quadro():
        if g["l"] is None: return
        anota()
        if g["f"] and len(g["l"]) % 6 == 1 and g["n"] < 9:
            from PySide6.QtCore import QTimer
            g["n"] += 1; n = f"{g['f']}-{g['n']}"; QTimer.singleShot(0, lambda: fotografa(n))
    r.win.frameSwapped.connect(quadro)
    def poe(**d): A["d"] = {**d, "em": time.time()}
    def fala(t, i=None, **d): poe(estado="respondendo", fala="pergunta de teste", resposta=t, i=len(t.split()) - 1 if i is None else i, **d)
    def grava(f=None): g.update(l=[], f=f, n=0)
    def para(): l, g["l"] = g["l"], None; return l
    def confere(n, l, luzes=True):
        """Do primeiro quadro que andou ate sumir."""
        l = l[max(0, next((j for j, q in enumerate(l) if q[0] != l[0][0]), 1) - 1):]; fim = next((j for j, q in enumerate(l) if q[0] >= H), len(l) - 1); y = [q[0] for q in l[:fim + 1]]; dy = [b - a for a, b in zip(y, y[1:])] or [0]; v = l[:fim]
        r.v(n + ": sumiu", y[-1] >= H, y[-1]); r.v(n + ": so desce", min(dy) >= -.5, min(dy))
        r.v(n + ": sai devagar", dy[0] <= 12 and max(dy[:3]) <= 24, [round(x) for x in dy[:6]]); r.v(n + ": sem salto", max(dy) <= max(30, H * .06), round(max(dy)))
        r.v(n + ": pe preso na borda", all(a + b >= H - 1 for a, b, *_ in v), min((a + b - H for a, b, *_ in v), default=0))
        r.v(n + ": texto e titulo nao mudam", len({q[2:4] for q in v}) == 1, len({q[2:4] for q in v})); luzes and r.v(n + ": a luz vai junto", all(q[4] for q in v), sum(q[4] for q in v))
        saida(n, l, fim)
    def saida(n, l, fim): r.v("       %s: %d medidas, y de %d a %d" % (n, fim, l[0][0], l[fim][0]), True)

    yield .5
    for n, t in (("comprida", L), ("curta", C)):
        fala(t); yield 2.2
        r.v(n + ": aberta e no lugar", abs(k.y() + k.height() - H) < 1.5 and (k.y() < 1) == (t is L), (k.y(), k.height()))
        r.foto(n + "-0"); grava(n); A["d"] = {**A["d"], "estado": "parado"}; yield 2.6
        confere(n, para())
    # X no meio da fala: ele ainda manda palavras ate calar
    fala(L, 20); yield 2.2
    r.foto("x-0"); grava("x"); r.toca("close"); yield .2
    A["d"] = {**A["d"], "i": 45}; yield 2.6
    confere("x", para()); r.v("x: pediu para calar", A["calou"] == 1, A["calou"]); r.v("x: continua fechada", not k.property("aberto"))
    # pergunta nova com a faixa descendo
    for n, t in (("nova", L), ("nova curta", C)):
        fala(t); yield 2.2
        y0 = k.y(); grava(n.replace(" ", "-")); A["d"] = {**A["d"], "estado": "parado"}
        for _ in range(200):
            if k.y() > y0 + (H - y0) * .35: break
            yield .01
        poe(estado="ouvindo", fala=""); yield 2.2
        l = para(); topo = [H - q[0] for q in l]; fim = topo[-1]; j = topo.index(min(topo)); r.v(n + ": abriu ouvindo", k.property("aberto") and k.property("titulo") == "Ouvindo" and abs(k.y() + k.height() - H) < 1.5, (k.y(), k.height()))
        r.v(n + ": nao some nem afunda antes de voltar", min(topo) >= (fim - 1 if t is L else 20), (min(topo), fim)); r.v(n + ": pe preso na borda", all(a + b >= H - 1 for a, b, *_ in l), min(a + b - H for a, b, *_ in l))
        r.v(n + ": sem salto", max(abs(b - a) for a, b in zip(topo, topo[1:])) <= H * .16, max(abs(b - a) for a, b in zip(topo, topo[1:])))
        poe(estado="parado"); yield 1.5
    # a conversa continua: tela toda vira faixa sem descolar do pe
    fala(L); yield 2.2
    grava("segue"); poe(estado="ouvindo", fala=""); yield 1.6
    l = para(); r.v("segue: pe preso na borda", all(a + b >= H - 1 for a, b, *_ in l), min(a + b - H for a, b, *_ in l)); r.v("segue: so encolhe", all(b >= a - .5 for (a, *_), (b, *_) in zip(l, l[1:])))
    poe(estado="parado"); yield 1.5
    # com cartao: espera a pessoa ler, e o X fecha tudo junto
    fala("Em Curitiba, hoje: sol, de 17 a 28 graus.", cartao=SEM); yield .6
    A["d"] = {**A["d"], "i": 7}; yield 1.4      # a voz anda, como de verdade
    A["d"] = {**A["d"], "estado": "parado"}; yield 1.2
    r.v("cartao: espera a pessoa ler", k.property("aberto")); r.foto("cartao-0"); grava("cartao"); r.toca("close"); yield 2.2
    confere("cartao", para(), luzes=False)
    fala("Em Curitiba, hoje: sol, de 17 a 28 graus.", cartao=SEM); yield 1.2
    A["d"] = {**A["d"], "estado": "parado"}; yield 8.5
    r.v("cartao: fecha sozinho", not k.property("aberto"))
    # aviso: o motivo fica escrito ate sumir (a ponte apaga o aviso junto com o "parado")
    poe(estado="erro", aviso={"titulo": "Achei que era comigo", "texto": "Se era, chame de novo.", "leve": True}); yield 1.6
    grava("aviso"); poe(estado="parado"); yield 2
    confere("aviso", para(), luzes=False)
    # depois de tudo, uma pergunta comum ainda abre
    poe(estado="ouvindo", fala=""); yield 1.4
    r.v("depois: abre e escuta", k.property("aberto") and k.y() < H - 100, k.y()); poe(estado="parado"); yield 1
