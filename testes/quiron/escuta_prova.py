"""Quando ele para de ouvir e quando segue ouvindo, sem IA, sem microfone e sem o programa de voz: som de mentira, em tempo real. Roda em qualquer Python 3."""
import array
import asyncio
import os
import random
import sys
import time
from unittest.mock import MagicMock, patch

A = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding="utf8")
sys.path[:0] = [os.path.join(A, "../../ct/opt/quiron"), os.path.join(A, "../../ct/opt/voz")]
for m in "websockets websockets.asyncio websockets.asyncio.client websockets.exceptions aioesphomeapi aioesphomeapi.model".split():
    sys.modules[m] = MagicMock()
import confirma  # noqa: E402
import continua_ia  # noqa: E402
import convite  # noqa: E402
import fim_de_fala  # noqa: E402
import pedido  # noqa: E402
import satelite  # noqa: E402
import wyoming  # noqa: E402

satelite.T = type("T", (), {"__getattr__": lambda s, n: n.replace("VOICE_ASSISTANT_", "")})()
fim_de_fala.voz_webrtc = lambda: lambda q: fim_de_fala.forca(q) > 300
satelite.mostra = lambda **k: None


def sem_ia(*_a):
    raise OSError


continua_ia.pergunta = sem_ia      # nunca fala com a IA da casa; cada caso diz o que ela responderia
g, erros, certas = random.Random(1), 0, 0
CHIADO = [g.gauss(0, 1) for _ in range(16000)]


def certo(nome, ok, veio=""):
    global erros, certas
    certas += bool(ok); erros += not ok
    if not ok:
        print("ERRO", nome, "->", veio, flush=True)


def som(s, forca):
    """Fala e musica sobem e descem, como silabas; o chiado e igual o tempo todo."""
    return array.array("h", [int(CHIADO[(i * 7 + i // 16000) % 16000] * forca * (.06 if forca > 1000 and i % 4000 > 2900 else 1)) for i in range(int(s * 16000))]).tobytes()


class Caso:
    """partes: [(segundos, forca)]. ouve(segundos de som) -> o que o Whisper escreveria."""
    def __init__(self, colado, partes, ouve, resposta="Pronto.", perguntou=False):
        self.colado, self.partes, self.ouve, self.resposta = colado, partes, ouve, resposta
        self.ev, self.pediu = [], []
        self.s = satelite.Satelite(self, False)
        if perguntou:
            self.s.perguntou, self.s.ate = True, time.monotonic() + 9

    def send_voice_assistant_event(self, tipo, dados):
        self.ev.append((tipo, dados, time.monotonic()))

    def tem(self, n):
        return next((d for t, d, _ in self.ev if t == n), None)

    async def roda(self):
        await self.s.comeca(0, 0, 0, 0)
        ini = prox = time.monotonic()
        if self.colado:
            for i in range(0, len(self.colado), 2048):
                await self.s.som(self.colado[i:i + 2048])
        x = b"".join(som(*p) for p in self.partes)
        for i in range(0, len(x), 2048):
            if self.tem("RUN_END"):
                break
            await self.s.som(x[i:i + 2048]); prox += .064
            await asyncio.sleep(max(0, prox - time.monotonic()))
        for _ in range(40):
            if self.tem("RUN_END"):
                break
            await asyncio.sleep(.05)
        self.t = next((t for e, _, t in self.ev if e == "STT_VAD_END"), ini + 99) - ini
        return self


VOZ, MUSICA, NADA = 5000, 2600, 20
atual = {}


def transcreve(pcm, **_k):
    time.sleep(.3)
    return atual["f"](pcm)


async def casos():
    so = sys.argv[1:]      # python escuta_prova.py musica: so os casos com essa palavra no nome
    # cada caso tem o seu Whisper: o texto depende so do tamanho do som, e o tamanho do som diz de que caso e
    colada = som(.9, VOZ) + som(.2, NADA)
    async def um(nome, c, confere):
        if so and not any(x in nome for x in so):
            return
        async def pede(texto, ouvir, ensaio):
            c.pediu.append(texto); return {"resposta": c.resposta, "texto": texto, "pergunta": False, "feito": []}
        atual["f"] = c.ouve
        with patch.object(satelite, "pede", pede), patch.object(wyoming, "transcreve", transcreve), patch.object(wyoming, "fala", lambda t: (22050, b"\0\0" * 2205, 0)), patch.object(satelite.Satelite, "_guarda", lambda *a: "x"):
            await c.roda()
        certo(nome, confere(c), (round(c.t, 1), c.pediu, [(e, d) for e, d, _ in c.ev]))
        print(f"  {nome}: parou de ouvir em {c.t:.1f} s, pediu {c.pediu}", flush=True)
    seg = lambda p: len(p) / 32000
    await um("cumprimento colado no nome", Caso(colada, [(8, NADA)], lambda p: "Olá, tudo bem?", "Tudo certo por aqui. Me diga o que você quer fazer."), lambda c: c.pediu == ["Olá, tudo bem?"] and c.t < 2.5 and c.tem("INTENT_END")["continue_conversation"] == "1")
    await um("so o nome", Caso(colada, [(8, NADA)], lambda p: "Hey, kiddo."), lambda c: not c.pediu and c.tem("ERROR")["code"] == "nome")
    await um("fala curta em duvida: responde a ela", Caso(colada, [(8, NADA)], lambda p: "Be it!"), lambda c: c.pediu == ["Be it!"] and c.t < 5 and not c.tem("ERROR"))
    await um("fala em duvida e depois o pedido", Caso(colada, [(1.5, NADA), (1.6, VOZ), (3, NADA)], lambda p: "Eu quero" if seg(p) < 2.1 and not atual.get("v") and not atual.update(v=1) else "Acende a luz da cozinha."), lambda c: c.pediu == ["Acende a luz da cozinha."])
    await um("nome e depois o pedido", Caso(colada, [(3, NADA), (1.6, VOZ), (3, NADA)], lambda p: "Hey Keto!" if not atual.get("w") and not atual.update(w=1) else "Próxima música."), lambda c: c.pediu == ["Próxima música."])
    await um("pedido curto com musica alta", Caso(b"", [(.4, MUSICA), (.9, VOZ), (14, MUSICA)], lambda p: "Pausar."), lambda c: c.pediu == ["Pausar."] and c.t < 8)
    await um("pedido completo, com musica que volta", Caso(colada, [(.1, NADA), (14, MUSICA)], lambda p: "Pausar."), lambda c: c.pediu == ["Pausar."] and c.t < 5)
    await um("conversa com musica", Caso(b"", [(.3, NADA), (3, VOZ), (17, MUSICA)], lambda p: "Quem dirigiu Ainda Estou Aqui?"), lambda c: c.pediu == ["Quem dirigiu Ainda Estou Aqui?"] and c.t < 13)
    txt = "me explica como funciona um motor a combustão e por que ele esquenta tanto e qual a diferença dos outros motores".split()
    voz = [(.3, NADA), (1.8, VOZ), (3, NADA)]
    for r in (True, False):
        with patch.object(continua_ia, "pergunta", lambda *_a: r):
            await um(f"fecha: a IA decide {r}", Caso(b"", voz, lambda p: "acende o spot e fica comigo aí", "Acendi a luz do spot."), lambda c: c.tem("INTENT_END")["continue_conversation"] == str(int(r)))
    await um("fecha: vazio no meio da conversa, pede para repetir", Caso(b"", voz, lambda p: "", perguntou=True), lambda c: not c.pediu and not c.tem("ERROR") and c.tem("INTENT_END")["continue_conversation"] == "1" and c.tem("TTS_START")["text"] == "Não entendi. Pode repetir?")
    x = Caso(b"", voz, lambda p: "", perguntou=True); x.s.perdido = True
    await um("fecha: vazio duas vezes, acaba", x, lambda c: c.tem("ERROR")["code"] == "confuso")
    await um("fecha: vazio num chamado novo, avisa", Caso(b"", voz, lambda p: ""), lambda c: c.tem("ERROR")["code"] == "confuso")
    await um("nao fecha", Caso(b"", [(.3, NADA), (1.8, VOZ), (3, NADA)], lambda p: "Desligar a lâmpada cozinha, mas continue falando comigo, tá? Não fecha.", "Apaguei a luz."), lambda c: c.pediu == ["Desligar a lâmpada cozinha"] and c.tem("INTENT_END")["continue_conversation"] == "1" and "Não fecha" in c.tem("STT_END")["text"])
    await um("quem fala bastante nao e cortado", Caso(b"", [(.3, NADA), (11, VOZ), (3, NADA)], lambda p: " ".join(txt[:int(seg(p) * 1.8)])), lambda c: c.t > 11 and len(c.pediu) == 1)
    await um("pedido completo que continua", Caso(b"", [(.3, NADA), (4, VOZ), (3, NADA)], lambda p: "Acende a luz da cozinha" + (" e do quarto" if seg(p) > 3 else "")), lambda c: c.t > 4 and c.pediu == ["Acende a luz da cozinha e do quarto"])
    await um("chamou de novo no meio da conversa", Caso(b"", [(.3, NADA), (.9, VOZ), (1.4, NADA), (1.6, VOZ), (3, NADA)], lambda p: "Hey, Kittle!" if not atual.get("z") and not atual.update(z=1) else "Tocar Timaya.", perguntou=True), lambda c: c.pediu == ["Tocar Timaya."])


def textos():
    for t, q in {"Hey, kiddo.": 1, "Hey, Kittle!": 1, "Hey Keto!": 1, "Rei Guido.": 1, "Ei, Kiro!": 1, "Ei, Carlos": 0, "Olá": 0, "Hey Quíron, pausa": 0, "quinta": 0}.items():
        certo("so o nome: " + t, satelite.so_o_nome(t) == bool(q))
    for t, q in {"Eu quero.": 1, "Be it!": 1, "Olá, tudo bem?": 0, "Quem é você?": 0, "Colocar o volume 20%.": 0, "Pausar.": 0, "tchau": 0}.items():
        certo("talvez so o nome: " + t, satelite.resto_do_nome(t) == bool(q))
    for d, r, f, q in (("Olá, tudo bem?", "Tudo certo por aqui. Me diga o que você quer fazer.", [], 1), ("oi", "Oi!", [], 1), ("boa noite", "Boa noite!", [], 0), ("quem é você", "Sou o Quíron, estou aqui para te ajudar.", [], 1), ("acende a luz", "Acendi a luz.", [1], 0),
                       ("quem dirigiu", "Foi o Walter Salles.", [], 0), ("x", "Como posso te ajudar? É só falar.", [], 1), ("vai chover", "Amanhã chove. Se precisar, é só chamar.", [], 0)):
        certo("segue: " + r, convite.segue({"texto": d, "resposta": r, "feito": f}) == bool(q))
    for t, q in {"Desligar a lâmpada cozinha, mas continue falando comigo, tá? Não fecha.": "Desligar a lâmpada cozinha", "Desliga a luz e não fecha, tá?": "Desliga a luz", "Continue falando comigo.": "", "Não fecha e liga o spot": "liga o spot", "Fica aberto. Que horas são?": "Que horas são?",
                 "Não fecha o portão": None, "Continue ouvindo música": None, "não desliga a luz da cozinha": None, "Continua a música": None, "Fecha a cortina": None, "liga o spot": None}.items():
        certo("nao fecha: " + t, convite.fica(t) == ((t, False) if q is None else (q, True)), convite.fica(t))
    s = satelite.Satelite(None, False); luz = {"texto": "liga o spot", "resposta": "Acendi a luz.", "feito": [1]}
    certo("luz sozinha fecha", not s._continua(luz)); s.fica = True
    certo("pediu para nao fechar: vale para os pedidos seguintes", s._continua(luz) and s._continua(luz)); certo("tchau fecha", not s._continua({"texto": "boa noite", "resposta": "Boa noite!"}))
    luz = {"texto": "acende o spot e fica comigo aí", "resposta": "Acendi a luz do spot.", "feito": [1]}
    certo("sem IA: valem as listas", continua_ia.decide(luz) is False and continua_ia.decide({"texto": "oi", "resposta": "Oi!"}) is True)
    for x in (True, False, None):
        with patch.object(continua_ia, "pergunta", lambda *_a: x):
            certo(f"a IA disse {x}", continua_ia.decide(luz) is bool(x))
    with patch.object(continua_ia, "pergunta", lambda *_a: 1 / 0):      # nem pergunta
        certo("comando sozinho, tchau e pergunta nao gastam a IA", continua_ia.decide({"texto": "continua a música", "resposta": "Continuando.", "feito": [1]}) is False and continua_ia.decide({"texto": "boa noite", "resposta": "Boa noite!"}) is False and continua_ia.decide({"texto": "x", "resposta": "Qual luz?"}) is True)
    for t, q in {"toque entao": 1, "toca essa": 1, "pode tocar": 1, "pode ser": 1, "sim": 1, "nao": 0, "toca evidencias": 0, "toca outra": 0}.items():
        certo("toco essa: " + t, bool(pedido.TOCA_ESSA.fullmatch(t)) == bool(q))
    for t, n, q in ((" E aí, Tito.", [.98, .99, .9999, .99, .99, .99], True), (" Rei Guido.", [.99, .994, .997], True), (" Rei Guido.", [.99], False), (" E aí, cozinha?", [.98, .9995, .99], False), (" Eu te quero mais que tudo.", [.99, .99, .997], False)):
        certo("o nome vale: " + t, confirma.decide(t, n) is q)


textos()
asyncio.run(casos())
print("escuta:", certas, "certas,", erros, "erradas")
sys.exit(bool(erros))
