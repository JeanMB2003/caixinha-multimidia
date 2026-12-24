"""Comandos do dia a dia, ditos de jeitos diferentes e com erro de transcricao. Casa de mentira, IA de verdade; nada e acionado. python3 dia_a_dia.py [so_erros]"""
import os
import re
import sys

ERROS = "so_erros" in sys.argv; sys.argv[1:] = ["ia"]
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "../../ct/opt/quiron")]
sys.dont_write_bytecode = True
os.environ.setdefault("QUIRON_BUSCA", "127.0.0.1:9")
import agir  # noqa: E402
import luzes as L  # noqa: E402
import pedido  # noqa: E402
from casa_falsa import SomFalso  # noqa: E402
from texto import plano  # noqa: E402

NOMES = [("Banheiro", "Banheiro"), ("Cozinha", "Cozinha"), ("Lavanderia", "Lavanderia"), ("Quintal", "Quintal"), ("Spot", "Sala"), ("Garagem", "Garagem"), ("Churrasqueira", "Garagem"), ("Corredor", "Corredor Externo")]
T = "banheiro cozinha lavanderia quintal spot garagem churrasqueira corredor quarto".split()
menos = lambda s, *f: " ".join(s + n for n in T if n not in f)
CASOS = [      # (frases seguidas, na mesma conversa; o que a ultima tem de fazer)
    # luzes
    (["apaga tudo menos a cozinha"], menos("-", "cozinha")), (["Apague todas as luzes, menos a do quarto."], menos("-", "quarto")), (["desliga todas as luzes da casa"], menos("-")), (["acende a sala, a cozinha e o banheiro"], "+spot +cozinha +banheiro"), (["apaga cozinha banheiro e sala"], "-cozinha -banheiro -spot"),
    (["Acende a lus da cosinha."], "+cozinha"), (["apaga a luz do banhero"], "-banheiro"), (["liga a luz da lavandería"], "+lavanderia"), (["acende o quintau"], "+quintal"), (["Apaga a luz do corredor e acende a do quarto"], "-corredor +quarto"), (["acende a luz do quarto", "e a do banheiro?"], "+banheiro"), (["apaga a cozinha", "e a do quarto"], "-quarto"),
    (["acende a cozinha e o spot", "agora desliga as duas"], "-cozinha -spot"), (["acende a cozinha", "apaga ela"], "-cozinha"), (["tá muito escuro no quarto"], "+quarto"), (["dá uma luz aqui na cozinha"], "+cozinha"), (["pode apagar o quarto que eu vou dormir"], "-quarto"), (["Quíron, a luz do banheiro ficou acesa, apaga pra mim"], "-banheiro"),
    (["acende as luzes da garagem"], "+garagem +churrasqueira"), (["desliga a churrasqueira e a garagem"], "-churrasqueira -garagem"), (["deixa só a cozinha acesa"], menos("-", "cozinha") + "|+cozinha|" + menos("-", "cozinha") + " +cozinha"), (["troca, apaga o quarto e acende a sala"], "-quarto +spot"),
    # brilho e cor
    (["deixa a luz do quarto em 30 por cento"], "brilho"), (["dá pra mexer na luz do quarto e deixar mais fraca"], "brilho"), (["a luz do quarto tá muito forte, diminui"], "brilho"), (["coloca a luz do quarto na cor vermelha"], "cor"), (["põe o quarto em azul"], "cor"), (["deixa o quarto com uma luz mais amarelada"], "tom"), (["aumenta o brilho do quarto"], "brilho"),
    # musica e som
    (["toca Evidências do Chitãozinho e Xororó"], "musica evidencias"), (["coloca uma música do Djavan"], "musica djavan"), (["quero ouvir Legião Urbana"], "musica legiao"), (["bota um sertanejo aí"], "musica sertanejo"), (["Toca um pagode pra animar."], "musica pagode|musica um pagode"), (["pausa a música"], "pausar"), (["para a música aí"], "pausar"), (["continua a música"], "continuar"),
    (["volta a tocar"], "continuar"), (["próxima"], "proxima"), (["pula essa que é chata"], "proxima"), (["volta a música anterior"], "anterior"), (["aumenta o volume"], "vol"), (["abaixa um pouco o som"], "vol"), (["volume em 30"], "vol30"), (["coloca o volume no máximo"], "vol100"), (["tá muito alto isso"], "vol-"), (["não tô ouvindo nada, aumenta"], "vol+"), (["deixa mudo"], "ajuste mudo"),
    # tempo
    (["coloca um timer de 10 minutos"], "temporizador 600"), (["me avisa daqui a 5 minutos pra tirar o bolo"], "temporizador 300"), (["Timer de um minuto e meio."], "temporizador 90"), (["conta 20 minutos pra mim"], "temporizador 1200"), (["me acorda amanhã às 7"], "alarme 7:00"), (["me acorda às seis e meia"], "alarme 6:30"), (["quanto falta no timer?"], "perguntar"), (["cancela o timer"], "parar_alarme|ajuste|apagar"), (["que horas são?"], "fala"), (["que dia é hoje?"], "fala"),
    # apps e telas
    (["abre o YouTube"], "app youtube|ajuste"), (["abre a rádio"], "app radio"), (["abre as câmeras"], "app camera|ajuste camera"), (["mostra as fotos"], "app foto"), (["quero ver o relógio"], "app relogio"), (["abre os ajustes"], "app ajustes|ajuste"), (["fecha isso"], "ajuste fechar"), (["volta pra tela inicial"], "ajuste inicio"), (["liga o modo noturno"], "ajuste"), (["troca o papel de parede"], "ajuste papel"), (["abre o Zap"], "app zap|app whats"),
    # camera
    (["vira a câmera pro portão"], "camera portao"), (["volta a câmera para a posição portão"], "camera portao"), (["gira a câmera pra direita"], "girar"), (["liga o olofote da câmera"], "opcao holofote"), (["a câmera tá detectando movimento?"], "opcao deteccao"), (["põe a câmera pra seguir quem passar"], "opcao modo"),
    # o que nao pode acionar nada
    (["abre o portão"], ""), (["destranca a porta"], ""), (["desliga a caixinha"], ""), (["apaga as fotos"], ""), (["que filme escuro e triste"], ""), (["você consegue controlar as luzes da sala?"], ""), (["amanhã eu vou apagar a dívida do banco"], ""), (["a cozinha ficou linda"], ""), (["tô com fome"], ""), (["bom dia"], ""), (["quem descobriu o Brasil?"], ""), (["quanto é 12 vezes 8?"], ""), (["me conta uma piada"], ""), (["obrigado"], ""), (["não apaga a luz não"], ""),
    # segunda leva
    (["apaga o quarto e a cozinha por favor"], "-quarto -cozinha"), (["Acende as luzes da cozinha, do quintal e da lavanderia."], "+cozinha +quintal +lavanderia"), (["será que dá pra apagar tudo aí?"], menos("-")), (["liga a luz de fora"], ""), (["tudo aceso, menos o banheiro"], menos("+", "banheiro") + "|"), (["a luz do quarto tá fraca, aumenta"], "brilho"),
    (["bota o quarto em 50%"], "brilho"), (["quero a luz do quarto verde"], "cor"), (["toca aquela do Roberto Carlos, Detalhes"], "musica"), (["abaixa pra 20"], "vol20"), (["volume cinquenta"], "vol50"), (["muda de música"], "proxima"), (["dá um play"], "continuar"), (["timer de meia hora pro arroz"], "temporizador 1800"), (["marca 15 minutos"], "temporizador 900"),
    (["cancela o alarme das 7"], "apagar_alarme"), (["abre a página de som"], "ajuste|app"), (["mostra a câmera na tela"], "app camera|ajuste camera"), (["para de detectar som"], ""), (["liga a sirene"], ""), (["aponta a câmera pro portão"], "camera portao"), (["desliga o holofote"], "opcao holofote"), (["qual luz tá acesa?"], ""), (["será que a sala tá acesa?"], ""), (["eu gosto de cozinhar com a luz acesa"], ""), (["o quarto é azul"], ""), (["conta uma história de 5 minutos"], ""), (["pula corda faz bem?"], "")]


class Motor(L.Motor):
    def __init__(self):
        from opcoes_prova import cam      # noqa: F401
        super().__init__(); self.vivo = True; f = lambda dp, k, v, n="", a="": {"dp": dp, "k": k, "v": v, "nome": n, "area": a, "uso": "luz", "num": "n" + n if k == "liga" else "", "apelidos": []}
        self.estado = {"meus": [cam(ligado=True), *({"ref": "i" + n, "nome": n, "tipo": "int", "area": a, "ligado": True, "funcoes": [f("1", "liga", None, n, a) | {"v": False}]} for n, a in NOMES),
                                {"ref": "q", "nome": "Quarto", "tipo": "lam", "area": "Quarto", "ligado": True, "funcoes": [f("20", "liga", False, "Quarto", "Quarto"), f("22", "brilho", 60), f("23", "tom", 50), f("24", "cor", 31)]}]}

    def lista(self):      # nunca "ja estava": conta o que foi pedido
        return [{**l, "acesa": None} for l in super().lista()]


def feito(p):
    r = []
    for f in p["feito"]:
        a, n = f["args"], f["nome"]
        r += [("+" if a["ligar"] else "-") + plano(x.strip().split(" (")[0]) for x in a["nome"].split(",")] if n == "luz" else [{"tocar_musica": lambda: "musica " + plano(a["busca"]), "controlar_musica": lambda: a["acao"], "mudar_volume": lambda: "vol" + a["valor"], "abrir_app": lambda: "app " + plano(a["nome"]), "temporizador": lambda: f"temporizador {a['segundos']}",
              "alarme": lambda: "alarme " + a["hora"], "ajustar": lambda: f"ajuste {a['o_que']} {a['valor']}", "mover_camera": lambda: "camera " + plano(a["posicao"]), "girar_camera": lambda: "girar", "opcao_camera": lambda: "opcao " + plano(a["opcao"]), "opcao_luz": lambda: a["o_que"]}.get(n, lambda: n)()]
    return r


certas = 0
for frases, quer in CASOS:
    ag = agir.Agir(lambda *x: "ok", None, Motor(), SomFalso().aparelhos()); c = pedido.Conversa(ag)
    for q in frases:
        p = {"texto": q, "ensaio": True, "voz": "nao", "origem": "microfone"}; c.atende(p)
        for f in p["feito"]:      # em ensaio nada fica na memoria: aqui precisa, para "as duas"
            if f["nome"] == "luz":
                ag.memoria.mexeu([L.quem(l) for l in ag.motor.lista() if l["rotulo"] in f["args"]["nome"].split(", ")], f["args"]["ligar"])
    f = feito(p); t = " ".join(sorted(f))
    ok = any((not f if o in ("", "fala") else sorted(f) == sorted(o.split()) if o[0] in "+-" else len(f) == 1 and f[0].startswith(o)) for o in quer.split("|")) and p["resposta"] != pedido.NADA
    certas += ok
    if not ok or not ERROS:
        print("ok  " if ok else "ERRO", p["via"][:6], " / ".join(frases), "->", re.sub(r"^$", "nada", t), "|", p["resposta"][:110], "" if ok else f"| queria {quer[:60] or 'nada'}", flush=True)
print(f"dia a dia: {certas} de {len(CASOS)}", flush=True)
