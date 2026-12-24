"""Quem decide melhor se a conversa segue aberta: as regras (convite.py) ou a IA? So mede: nada e acionado. Para sozinho se alguem usar a voz.
As frases foram escritas antes de medir, de proposito com jeitos de falar que nao estao nas listas."""
import json
import os
import re
import statistics
import sys
import time

A = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path[:0] = [os.path.join(A, "../../ct/opt/quiron")]
import continua_ia  # noqa: E402
import convite  # noqa: E402
import modelo  # noqa: E402

VOZ = "/run/voz/estado.json"
# (grupo, pessoa, resposta, mandou fazer algo, segue?)
C = [
    ("pede para ficar", "acende o spot e fica comigo aí", "Acendi a luz do spot.", 1, 1), ("pede para ficar", "apaga a cozinha, mas não vai embora ainda", "Apaguei a luz da cozinha.", 1, 1), ("pede para ficar", "liga o spot que eu ainda quero falar mais", "Acendi a luz do spot.", 1, 1),
    ("pede para ficar", "volume 30, e espera que tem mais coisa", "Volume em 30.", 1, 1), ("pede para ficar", "desliga a cozinha e me escuta, tenho outro pedido", "Apaguei a luz da cozinha.", 1, 1), ("pede para ficar", "liga a cozinha e deixa o microfone ligado", "Acendi a luz da cozinha.", 1, 1),
    ("pede para ficar", "pausa a música, mas vamos continuar conversando", "Pausei.", 1, 1), ("pede para ficar", "não encerra a conversa, acende o quarto", "Acendi a luz do quarto.", 1, 1), ("pede para ficar", "troca a saída para a caixa de som, já te falo o resto", "Saída alterada para Caixas de som.", 1, 1), ("pede para ficar", "acende a luz e continua na escuta", "Acendi a luz.", 1, 1),
    ("so comando", "acende a luz da cozinha", "Acendi a luz da cozinha.", 1, 0), ("so comando", "pausar", "Pausei.", 1, 0), ("so comando", "toca Tim Maia", "Tocando O Descobridor dos Sete Mares, de Tim Maia.", 1, 0), ("so comando", "abrir modo música", "Modo música ligado.", 1, 0), ("so comando", "continua a música", "Continuando.", 1, 0),
    ("so comando", "não desliga a luz do quarto, só a da cozinha", "Apaguei a luz da cozinha.", 1, 0), ("so comando", "fecha o YouTube", "Fechei o YouTube.", 1, 0), ("so comando", "deixa a luz da cozinha ligada", "A luz da cozinha já estava acesa.", 1, 0), ("so comando", "volume vinte", "Volume em 20.", 1, 0), ("so comando", "coloca um alarme às sete", "Alarme marcado para as sete.", 1, 0),
    ("so comando", "trocar saída para HT-S400", "Saída alterada para HT-S400.", 1, 0), ("so comando", "toca Continue Falando de Amor", "Tocando Continue Falando de Amor.", 1, 0),
    ("ele convida", "tudo certo aí?", "Tudo ótimo. Qual vai ser a de hoje?", 0, 1), ("ele convida", "você está aí?", "Estou sim, manda ver.", 0, 1), ("ele convida", "quero pedir uma coisa", "Claro, estou te ouvindo.", 0, 1), ("ele convida", "me ajuda com uma dúvida", "Com certeza, conta aí qual é a dúvida.", 0, 1), ("ele convida", "boa tarde Quíron", "Boa tarde! Precisa de algo? Fique à vontade.", 0, 1),
    ("ele convida", "tô entediado", "Que tal uma música ou uma piada? Escolhe aí.", 0, 1), ("ele convida", "preciso de uma receita", "Beleza, qual prato você quer fazer? Me passa os ingredientes.", 0, 1), ("ele convida", "vamos brincar de adivinhação", "Vamos! Pensei em um animal com listras. Tenta adivinhar.", 0, 1), ("ele convida", "posso te contar um segredo", "Pode contar, sou todo ouvidos.", 0, 1), ("ele convida", "me testa em matemática", "Quanto é sete vezes oito? Pense e responda.", 0, 1),
    ("puxa papo", "e aí meu amigo, como foi o seu dia", "Foi tranquilo por aqui, cheio de luzes e músicas.", 0, 1), ("puxa papo", "tô triste hoje", "Sinto muito. Às vezes desabafar ajuda bastante.", 0, 1), ("puxa papo", "quero conversar um pouco", "Adoro uma boa conversa.", 0, 1), ("puxa papo", "salve Quíron", "Salve! Tudo na paz.", 0, 1), ("puxa papo", "fala comigo que eu tô sozinho", "Estou aqui com você.", 0, 1),
    ("so informacao", "quem dirigiu Titanic", "O Titanic foi dirigido pelo James Cameron.", 0, 0), ("so informacao", "que horas são", "São dez e quinze.", 0, 0), ("so informacao", "quantos anos tem a Xuxa", "A Xuxa tem 63 anos.", 0, 0), ("so informacao", "vai chover amanhã", "Amanhã tem 20 por cento de chance de chuva.", 0, 0), ("so informacao", "qual a capital do Chile", "A capital do Chile é Santiago.", 0, 0),
    ("so informacao", "o Palmeiras ganhou ontem", "Ganhou, dois a zero contra o Santos.", 0, 0), ("so informacao", "quanto é 15 vezes 12", "180.", 0, 0), ("so informacao", "quem escreveu Dom Casmurro", "Foi Machado de Assis.", 0, 0),
    ("despedida", "por hoje é só", "Pode chamar sempre que precisar de algo.", 0, 0), ("despedida", "valeu, era isso mesmo", "Disponha! Se precisar, pode me chamar.", 0, 0), ("despedida", "vou dormir agora", "Descanse bem, até amanhã.", 0, 0), ("despedida", "não quero mais nada", "Certo, fico por aqui.", 0, 0), ("despedida", "agora eu vou assistir um filme, depois a gente se fala", "Bom filme! Me conta depois se é bom.", 0, 0), ("despedida", "beleza, já resolvi", "Que bom que deu certo.", 0, 0),
]

def parada():
    e = json.load(open(VOZ, encoding="utf8"))
    return e.get("estado") == "parado", time.time() - e.get("em", 0)


def regras(pessoa, resposta, fez):
    _, pediu = convite.fica(pessoa)
    p = {"texto": pessoa, "resposta": resposta, "feito": [1] if fez else []}
    return convite.segue(p) or pediu and not convite.TCHAU.search(convite.plano(pessoa))


def ia(pessoa, resposta, fez):
    """O caminho de verdade: "nao fecha" vale sempre; o resto, continua_ia.decide."""
    t = time.monotonic()
    v = convite.fica(pessoa)[1] or continua_ia.decide({"texto": pessoa, "resposta": resposta, "feito": [1] if fez else []})
    return v, time.monotonic() - t


def mostra(nome, saiu):
    grupos = {}
    for (g, p, _, _, quer), v in zip(C, saiu):
        a = grupos.setdefault(g, [0, 0]); a[1] += 1; a[0] += v == bool(quer)
    fecha = sum(v is not True and q for (*_, q), v in zip(C, saiu)); abre = sum(v is not False and not q for (*_, q), v in zip(C, saiu))
    print(f"== {nome}: {sum(a for a, _ in grupos.values())} de {len(saiu)}; fechou sem dever {fecha}; ficou aberto sem dever {abre}; " + ", ".join(f"{g} {a}/{b}" for g, (a, b) in grupos.items()), flush=True)
    print("   erros:", "; ".join(p for (_, p, _, _, q), v in zip(C, saiu) if v != bool(q)), flush=True)


mostra("regras de hoje", [regras(p, r, f) for _, p, r, f, _ in C])
if "ia" in sys.argv[1:]:
    ok, ha = parada()
    if not ok or ha < 180:
        sys.exit(f"voz usada ha {ha:.0f} s: nao medi a IA")
    if not modelo.na_placa():
        sys.exit("nenhum modelo carregado")
    antes = json.load(open(VOZ, encoding="utf8"))["em"]

    def quieta():
        if json.load(open(VOZ, encoding="utf8"))["em"] != antes:
            sys.exit("alguem usou a voz: parei")
        time.sleep(.1)
    saiu, ts = [], []
    for _, p, r, f, _ in C:
        quieta(); v, t = ia(p, r, f); saiu.append(v); ts.append(t)
    mostra("como fica na caixinha", saiu); print(f"   tempo a mais: mediana {statistics.median(ts):.2f} s, maior {max(ts):.2f} s", flush=True)
    # a pergunta a mais tira da memoria da placa o que a conversa ja tinha lido?
    for nome, entre in (("sem a decisao no meio", False), ("com a decisao no meio", True)):
        ts = []
        for q in ("me fala uma cor bonita", "gosta de samba?", "qual bicho é mais rápido?", "o que é saudade?", "me dá um conselho", "você gosta de café?"):
            quieta(); t = time.monotonic(); r = modelo.pensa(q); ts.append(time.monotonic() - t)
            if entre:
                continua_ia.pergunta(q, r["texto"])
        print(f"   resposta da conversa {nome}: mediana {statistics.median(ts):.2f} s", flush=True)
