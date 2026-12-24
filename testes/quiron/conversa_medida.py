"""Conversas com perguntas seguidas, sem repetir o nome. IA de verdade; busca de mentira que responde com um texto pronto. Nada e acionado. python3 conversa_medida.py"""
import json
import os
import re
import sys
import time

qual, sys.argv[1:] = (sys.argv[1:] or [""])[0], []
R = os.environ.get("QUIRON_RESERVA", "")
import web  # noqa: E402,F401
import busca  # noqa: E402
import naturais as N  # noqa: E402
import agir  # noqa: E402
import pedido  # noqa: E402
from casa_falsa import SomFalso  # noqa: E402
from texto import plano  # noqa: E402

SABE = {"xuxa": "Xuxa Meneghel é apresentadora, nasceu em 27 de março de 1963 em Santa Rosa. Tem uma filha, Sasha Meneghel. Namora o ator Junno Andrade.", "palmeiras": "O Palmeiras ganhou a Libertadores, a Copa do Brasil e o Paulista em 2026. O técnico é Abel Ferreira. O próximo jogo é dia 14 de janeiro contra o Santos.",
        "percy": "A terceira temporada de Percy Jackson tem oito episódios. A série é estrelada por Walker Scobell e passa no Disney+.", "gta": "GTA 6 saiu em 19 de novembro de 2026 para PlayStation 5 e Xbox. Custa R$ 449.", "curitiba": "Curitiba tem 1,8 milhão de habitantes. O prefeito é Eduardo Pimentel. Foi fundada em 1693.", "titanic": "Titanic foi dirigido por James Cameron em 1997, com Leonardo DiCaprio. Ganhou 11 Oscars.", "londrina": "Londrina tem 580 mil habitantes."}
PAPOS = [      # (falas, o que a ultima busca tem de citar)
    [("quantos anos tem a Xuxa?", "xuxa", "63|sessenta e tres"), ("e onde ela nasceu?", "xuxa", "santa rosa"), ("ela tem filhos?", "xuxa", "sasha|filha"), ("com quem ela namora?", "xuxa", "junno")],
    [("quais títulos o Palmeiras ganhou esse ano?", "palmeiras", "libertadores"), ("quem é o técnico?", "palmeiras", "abel"), ("e o próximo jogo?", "palmeiras", "santos|14")],
    [("qual a temporada atual de Percy Jackson?", "percy", "terceira|3"), ("quantos episódios tem?", "percy", "oito|8"), ("e quem faz o papel principal?", "percy", "scobell"), ("passa onde?", "percy", "disney")],
    [("GTA 6 já foi lançado?", "gta", "novembro|sim|saiu"), ("quanto custa?", "gta", "449|quatrocentos"), ("sai pra quais videogames?", "gta", "xbox|playstation")],
    [("quantos habitantes tem Curitiba?", "curitiba", "1,8|milhao"), ("e Londrina?", "londrina.*habitantes|habitantes.*londrina|populacao.*londrina", "580|quinhentos"), ("quem é o prefeito de Curitiba?", "curitiba", "pimentel"), ("e quando a cidade foi fundada?", "curitiba", "1693")],
    [("quem dirigiu Titanic?", "titanic", "cameron"), ("e em que ano saiu?", "titanic", "1997"), ("ganhou quantos Oscars?", "titanic", "11|onze"), ("quantos anos tem a Xuxa?", "^(?!.*titanic).*xuxa", "63|sessenta e tres")]]
if qual == "ineditas":      # escritas depois de o codigo estar pronto
    SABE = {"senna": "Ayrton Senna nasceu em São Paulo, ganhou três campeonatos de Fórmula 1 e morreu em 1994 em Ímola. Dirigiu pela McLaren.", "bahia": "O Bahia foi fundado em 1931. O técnico é Rogério Ceni. Joga na Arena Fonte Nova.", "ruptura": "Ruptura tem duas temporadas, é estrelada por Adam Scott e passa na Apple TV+.", "switch": "O Nintendo Switch 2 custa R$ 4.499 e foi lançado em junho de 2025.", "portugal": "A capital de Portugal é Lisboa. Tem 10,7 milhões de habitantes. A moeda é o euro.", "chile": "A capital do Chile é Santiago. A moeda é o peso.", "anitta": "Anitta se chama Larissa Machado e nasceu no Rio de Janeiro em 30 de março de 1993."}
    PAPOS = [[("quem foi Ayrton Senna?", "senna", "."), ("ele ganhou quantos campeonatos?", "senna", "tres|3"), ("e morreu quando?", "senna", "1994"), ("em que cidade nasceu?", "senna", "sao paulo")],
             [("o Bahia foi fundado quando?", "bahia", "1931"), ("quem treina o time?", "bahia", "ceni"), ("e onde joga?", "bahia", "fonte nova")],
             [("Ruptura tem quantas temporadas?", "ruptura", "duas|2"), ("onde dá pra assistir?", "ruptura", "apple"), ("quem é o ator principal?", "ruptura", "scott")],
             [("quanto custa o Switch 2?", "switch", "4.?499|quatro mil"), ("e quando saiu?", "switch", "2025|junho")],
             [("qual a capital de Portugal?", "portugal", "lisboa"), ("e do Chile?", "chile", "santiago"), ("qual é a moeda de lá?", "chile", "peso")],
             [("qual o nome verdadeiro da Anitta?", "anitta", "larissa"), ("que idade ela tem?", "anitta", "33|trinta e tres"), ("quem foi Ayrton Senna?", "^(?!.*anitta).*senna", ".")]]
if qual == "real":
    PAPOS = [[("quem dirigiu o filme Ainda Estou Aqui?", "ainda estou", "^(?!.*nao (ach|encontr)).*salles"), ("quantos anos ele tem?", "salles", "^(?!.*nao (ach|encontr)).*(70|setenta)"), ("quantos habitantes tem a França?", "franca", "6[5-9]|sessenta"), ("e a da Itália?", "italia", "5[89]|cinquenta e (oito|nove)"), ("GTA 6 já foi lançado?", "gta", "^(?!.*(sera lancado|ainda nao|chega (no|em|dia)))"), ("quanto custa?", "gta|grand theft", "449|quatrocentos")],
             [("quem escreveu Dom Casmurro?", "casmurro", "^(?!.*nao (ach|encontr)).*machado"), ("quando ele morreu?", "machado", "1908")],
             [("quantos anos tem a Xuxa?", "xuxa", "63|sessenta e tres"), ("ela tem filhos?", "xuxa", "sasha|filha")], [("qual a temporada atual de Percy Jackson?", "percy", "."), ("quem faz o papel principal?", "percy", "scobell")], [("GTA 6 já foi lançado?", "gta", "^(?!.*(sera lancado|ainda nao|chega (no|em|dia)))"), ("e quanto custa?", "gta|grand theft", "449|quatrocentos")]]
JEITO = json.loads(os.environ.get("QUEM") or "null") or {"nome": "Quíron", "jeito": "Fala como alguém de casa: simpático, tranquilo, com humor seco quando couber.", "regras": "Uma ou duas frases costumam bastar.\nSe não souber ou não encontrar, diga isso, sem inventar."}      # QUEM="$(cat /var/lib/quiron/quem.json)": o jeito de verdade, sem copiar para ca
ANTES = [] if qual == "real" else [("quem dirigiu o filme Ainda Estou Aqui?", "Olha só, o filme foi dirigido pelo Walter Salles. Ele é um diretor bem conhecido, com outros trabalhos como Cidade de Deus e Central do Brasil."), ("quantos anos Walter Salles tem?", "Poxa, os resultados que eu achei falam que ele nasceu em 12 de abril de 1956, no Rio de Janeiro, então hoje ele está com setenta anos, viu?")]      # sem isto a conversa era curta demais, e passava aqui e falhava no ar
saiu, certas, total, oi = [], 0, 0, 0
if qual == "muda":      # depois de uma pergunta sobre o mundo, o que nao e continuacao nao pode herdar o assunto nem virar pesquisa
    busca._pede = lambda q, f, z: (saiu.append(plano(q)), ([f"Página: texto sobre {q}."], 0))[1]
    for q in ("obrigado", "tô cansado hoje", "conta uma piada", "acende a cozinha", "que horas são?", "quanto é 15 vezes 4?", "e aí, tudo bem com você?", "minha irmã tem quantos anos?", "apaga ela", "toca um Tim Maia", "abre as câmeras", "o que você acha disso?", "valeu", "legal", "quem pintou a mona lisa?", "qual a capital do peru?"):
        c = pedido.Conversa(agir.Agir(lambda *x: "ok", None, N.Motor(), SomFalso().aparelhos())); p = {"texto": "quantos anos tem a Xuxa?", "ensaio": True, "voz": "nao", "origem": "microfone"}; c.atende(p)
        saiu.clear(); p = {"texto": q, "ensaio": True, "voz": "nao", "origem": "microfone"}; c.atende(p); total += 1; ok = not saiu or "mona" in q and "xuxa" not in saiu[0] and "mona" in saiu[0] or "peru" in q and "xuxa" not in saiu[0] and "peru" in saiu[0]; certas += ok; print("ok  " if ok else "ERRO", q, "| buscou", saiu, "->", p["resposta"][:150], N.feito(p), flush=True)
    print(f"== nao misturou: {certas} de {total}", flush=True); os._exit(0)


def falsa(q, f, z):
    saiu.append(plano(q)); r = [v for k, v in SABE.items() if k in plano(q)]
    return [f"{q}: {x}" for x in r] or [f"Página: texto sobre {q}."], 0


if qual == "real":
    v = busca._pede; del os.environ["QUIRON_BUSCA"]; busca.RESERVA = R; busca._descanso["ate"] = time.monotonic() + 900; falsa = lambda q, f, z: (saiu.append(plano(q)), v(q, f, z))[1]
busca._pede = falsa
for falas in PAPOS:
    c = pedido.Conversa(agir.Agir(lambda *x: "ok", None, N.Motor(), SomFalso().aparelhos())); c.quem = JEITO; [c.agir.memoria.falou("casa", q, [{"role": "user", "content": q}, {"role": "assistant", "content": r, "web": True}], True) for q, r in ANTES]
    for i, (q, quer, resp) in enumerate(falas):
        saiu.clear(); busca._lembra.clear(); p = {"texto": q, "ensaio": True, "voz": "nao", "origem": "microfone"}; t = time.monotonic(); c.atende(p); t = time.monotonic() - t
        ok = any(re.search(quer, b) for b in saiu) and bool(re.search(resp, plano(p["resposta"]))); oi += bool(re.match(r"(e ai|ola|oi)\b", plano(p["resposta"])))
        if i:
            total += 1; certas += ok
        print("ok  " if ok else "ERRO", f"{t:.1f}s", "  " * bool(i) + q, "| buscou", saiu, "->", p["resposta"][:170], flush=True)
print(f"== seguiu o assunto e respondeu certo: {certas} de {total}; cumprimentou de novo: {oi}", flush=True); os._exit(0)
