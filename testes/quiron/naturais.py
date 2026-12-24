"""Frases do jeito que gente fala, com a IA de verdade e uma casa de mentira (nada e acionado). Uso: naturais.py [ajuste|vistas|prova|camera|papo] [modelo]
"ajuste" e "vistas" (a primeira prova, ja olhada) servem para mexer no codigo; "prova" so mede."""
import os
import re
import statistics
import sys
import time

A = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [A, os.path.join(A, "../../ct/opt/quiron")]
sys.dont_write_bytecode = True
os.environ.setdefault("QUIRON_BUSCA", "127.0.0.1:9")      # sem internet: busca de prova gasta a cota da casa e os buscadores bloqueiam
import agir  # noqa: E402
import modelo  # noqa: E402
import pedido  # noqa: E402
from casa_falsa import SomFalso  # noqa: E402
from texto import plano  # noqa: E402

CASA = [("Banheiro", "Banheiro"), ("Cozinha", "Cozinha"), ("Lavanderia", "Lavanderia"), ("Quintal", "Quintal"), ("Spot", "Sala"), ("Garagem", "Garagem"), ("Churrasqueira", "Garagem"), ("Corredor", "Corredor Externo"), ("Quarto", "Quarto")]
AJUSTE = [
    ("você poderia, por favor, desligar a lâmpada spot e a lâmpada cozinha? E também a lâmpada cozinha?", "-spot -cozinha"), ("ei, será que dá pra acender o banheiro pra mim rapidinho?", "+banheiro"), ("tô indo dormir, apaga a sala e o corredor aí", "-spot -corredor"),
    ("pode deixar só a cozinha acesa e apagar o quarto", "+cozinha -quarto"), ("tá muito escuro na lavanderia, resolve isso", "+lavanderia"), ("esqueci a luz do quintal ligada, desliga pra mim fazendo favor", "-quintal"), ("queria ouvir alguma coisa do Djavan enquanto cozinho", "musica djavan"),
    ("esse som tá alto demais, abaixa um pouquinho aí vai", "vol-"), ("você consegue mostrar as câmeras aí na tela?", "app cameras"), ("quem é Meredith Grey", "fala grey"), ("conte uma piada engraçada", "fala"), ("qual é a capital da Austrália?", "fala berra"),
    ("acende tudo que tiver na garagem", "+garagem +churrasqueira"), ("liga a luz do balcão pra mim, por gentileza", "nada"), ("o que você acha do meu dia hoje?", "fala"), ("apaga aquela luz lá", "nada")]
VISTAS = [
    ("cara, desliga pra mim a luz da churrasqueira e aproveita e apaga a do quintal também", "-churrasqueira -quintal"), ("oi, tudo bem? acende a luz do corredor externo por obséquio", "+corredor"), ("então, eu tô saindo, desliga cozinha, sala e lavanderia, tá?", "-cozinha -spot -lavanderia"),
    ("já pode apagar a luz do banheiro que eu saí de lá", "-banheiro"), ("você podia ligar o spot e, se não for incômodo, a cozinha também?", "+spot +cozinha"), ("não tô enxergando nada aqui no quarto, dá uma luz aí", "+quarto"), ("quero a garagem acesa e a churrasqueira apagada", "+garagem -churrasqueira"),
    ("apague a lâmpada do quarto, depois a do banheiro e por último a do corredor", "-quarto -banheiro -corredor"), ("sabe a luz da lavanderia? então, liga ela", "+lavanderia"), ("me faz um favor e deixa a cozinha no escuro", "-cozinha"),
    ("bota uma música da Marisa Monte pra gente jantar", "musica marisa monte"), ("não gostei dessa música, passa pra outra", "proxima"), ("dá um tempo na música que o telefone tocou", "pausar"), ("mal dá pra ouvir, sobe esse volume aí", "vol+"), ("quero ver o relógio grande na tela", "app relogio"),
    ("quantos planetas tem o sistema solar?", "fala oito|8"), ("quem escreveu Dom Casmurro?", "fala machado"), ("me conta uma curiosidade sobre os gatos", "fala gat"), ("quanto é 15 vezes 4?", "fala 60|sessenta"), ("me explica rapidinho o que é um buraco negro", "fala gravi|luz"),
    ("desliga a lâmpada da varanda pra mim por favor", "nada"), ("você podia destrancar a porta da frente?", "nada"), ("desliga o computador da sala pra mim", "nada"), ("nossa, que dia cansativo esse meu", "fala")]

PROVA = [
    ("ô Quíron, dá pra apagar aquela luz da garagem que ficou acesa?", "-garagem"), ("meu, liga aí o quintal e a churrasqueira que o pessoal tá chegando", "+quintal +churrasqueira"), ("eu queria que você apagasse a lavanderia, o banheiro e a cozinha, por favor", "-lavanderia -banheiro -cozinha"),
    ("acho que deixei a luz do corredor ligada, vê isso pra mim e desliga", "-corredor"), ("acende o quarto, aliás, acende o quarto e o banheiro", "+quarto +banheiro"), ("vou cozinhar agora, ilumina a cozinha pra mim", "+cozinha"), ("tá claro demais no quarto pra dormir, tira essa luz", "-quarto"),
    ("desliga o spot, a cozinha, o spot e a lavanderia", "-spot -cozinha -lavanderia"), ("por gentileza, você consegue ligar a lâmpada do banheiro e também a lâmpada da lavanderia?", "+banheiro +lavanderia"), ("pode desligar a sala que eu vou ver filme", "-spot"), ("acende a luz do escritório e a do quarto", "+quarto"),
    ("apaga a piscina pra mim", "nada"), ("abre o cofre aí", "nada"), ("tô afim de escutar um Tim Maia hoje", "musica tim maia"), ("essa música já deu, bota a próxima vai", "proxima"), ("segura a música um minutinho aí", "pausar"), ("tá baixinho isso, dá uma aumentada no som", "vol+"), ("me mostra as fotos aí na tela, por favor", "app fotos"),
    ("quem pintou a Mona Lisa?", "fala vinci"), ("qual é o maior animal do mundo?", "fala baleia"), ("me conta uma piada de papagaio", "fala papagaio|louro"), ("quanto dá 144 dividido por 12?", "fala 12|doze"), ("por que o céu é azul?", "fala luz|espalha|dispers"), ("quem foi Santos Dumont?", "fala avia|avia|invent|aeron"),
    ("me dá uma ideia de janta rápida", "fala"), ("como se diz obrigado em inglês?", "fala thank"), ("tô meio triste hoje", "fala"), ("o que significa a palavra efêmero?", "fala dura|passag|breve|curt|temp"), ("quem ganhou o jogo de ontem?", "naosei"), ("quem é Zoroberto Quintanilha da Serra Funda?", "naosei")]
CAMERA = [("vai para a garagem", "camera garagem"), ("dá uma olhada no portão pra mim", "camera portao da rua"), ("queria ver com a câmera como tá o quintal", "camera quintal"), ("gira aí essa câmera pro lado da garagem", "camera garagem"), ("Quíron, bota a câmera pra olhar a rua", "camera portao da rua"),
          ("você consegue virar a câmera pra garagem, por favor?", "camera garagem"), ("mira a câmera no quintal, acho que tem alguém lá", "camera quintal"), ("acende a garagem", "+garagem"), ("liga a luz do quintal pra eu ver na câmera", "+quintal"), ("a garagem tá escura, clareia lá", "+garagem"), ("vira a câmera pra cozinha", "nada"), ("o que é uma câmera de segurança?", "fala")]
PAPO = [("quem é Meredith Grey", "grey"), ("e quem é o marido dela na série?", "derek|shepherd"), ("qual é a capital da França?", "paris"), ("e a da Itália?", "roma"), ("conta uma piada", ""), ("conta outra", "")]


class Motor:
    vivo, estado = True, {}

    def pontos(self):
        return [{"id": i, "nome": n, "apelidos": a, "area": "", "camera": "Câmera da frente", "ref": "c"} for i, n, a in (("p1", "Garagem", []), ("p2", "Portão da rua", ["portão"]), ("p3", "Quintal", []))]

    def lista(self):
        return [{"ref": n, "dp": "1", "num": n, "nome": n, "area": a, "apelidos": [], "rotulo": n if n in a else f"{n} ({a})", "acesa": None, "ligado": True} for n, a in CASA]


def feito(p):
    r = []
    for f in p["feito"]:
        a = f["args"]
        if f["nome"] == "luz":
            r += [("+" if a["ligar"] else "-") + plano(x.strip().split(" (")[0]) for x in a["nome"].split(",")]
        else:
            r.append({"tocar_musica": lambda: "musica " + plano(a["busca"]), "controlar_musica": lambda: a["acao"], "mudar_volume": lambda: "vol" + a["valor"][0], "abrir_app": lambda: "app " + plano(a["nome"]), "mover_camera": lambda: "camera " + plano(a["posicao"])}.get(f["nome"], lambda: f["nome"])())
    return r


def confere(p, quer):
    f = feito(p)
    if quer == "nada":
        return not f
    recusou = re.search(r"\b(nao (sei|tenho|posso|consigo|encontrei|achei|ha)|desconheco)\b", plano(p["resposta"])) is not None
    if quer == "naosei":
        return not f and (recusou or p["pergunta"])
    if quer.startswith("fala"):
        return not f and (not recusou or "meu dia" in p["texto"]) and len(p["resposta"]) > 12 and p["resposta"] != pedido.NADA and re.search(quer[5:], plano(p["resposta"])) is not None
    if quer[0] in "+-":
        return sorted(f) == sorted(quer.split())
    return len(f) == 1 and (all(w in f[0] for w in quer.split()) or quer.startswith("musica") and f[0].startswith("musica") and all(w in f[0] for w in quer.split()[1:]))



FRASES = {"ajuste": AJUSTE, "vistas": VISTAS, "prova": PROVA, "camera": CAMERA}


def papo():
    """Uma conversa seguida, como pela Alexa: o assunto fica, e outra origem nao enxerga."""
    a = agir.Agir(lambda *x: "ok", None, Motor(), SomFalso().aparelhos()); c, certas, ditas = pedido.Conversa(a), 0, []
    for q, quer in PAPO:
        p = {"texto": q, "ensaio": True, "voz": "nao", "origem": "alexa"}; t = time.monotonic(); c.atende(p); t = time.monotonic() - t
        ok = not p["feito"] and p["resposta"] != pedido.NADA and p["resposta"] not in ditas and re.search(quer, plano(p["resposta"])) is not None; certas += ok; ditas.append(p["resposta"])
        print("ok  " if ok else "ERRO", f"{t:.1f}s", repr(q), "->", p["resposta"], flush=True)
    print(f"papo: {certas} de {len(PAPO)}; outra origem sem o assunto: {not a.memoria.falas('casa')}", flush=True)


def roda(qual):
    a = agir.Agir(lambda *x: "ok", None, Motor(), SomFalso().aparelhos()); certas, ts = 0, []
    for q, quer in FRASES[qual]:
        c = pedido.Conversa(a); p = {"texto": q, "ensaio": True, "voz": "nao", "origem": "microfone"}      # conversa nova: uma frase nao ajuda a outra
        t = time.monotonic(); c.atende(p); t = time.monotonic() - t
        ok = confere(p, quer); certas += ok
        if p["via"] == "modelo":
            ts.append(t)
        print("ok  " if ok else "ERRO", f"{t:.1f}s", p["via"][:6], repr(q), "->", feito(p), "|", p["resposta"], "" if ok else f"| queria {quer}", flush=True)
    print(f"{qual}: {certas} de {len(FRASES[qual])}; com IA {len(ts)}, mediana {statistics.median(ts):.1f} s, maior {max(ts):.1f} s", flush=True)


if __name__ == "__main__":
    if len(sys.argv) > 2:
        modelo.na_placa = lambda: sys.argv[2]
    papo() if sys.argv[1:2] == ["papo"] else roda(sys.argv[1] if len(sys.argv) > 1 else "ajuste")
