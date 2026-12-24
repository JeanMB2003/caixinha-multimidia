"""A IA pede a pesquisa como ferramenta: so sai o que pode sair, e o que falha tem saida. IA e busca de mentira. python testes/quiron/ferramenta_prova.py"""
import json
import os
import time

import web
import busca
import modelo
import pedido
import pesquisa_ia

certo, buscas = web.certo, web.buscas
ia = {"ch": [], "t": "", "conversa": "Oi!"}
vistas = []


def _pede(m, k, corpo=None, prazo=20):
    if k == "/api/ps":
        return {"models": [{"name": "falso"}]}
    vistas.append(corpo)
    if "tools" in corpo:
        return {"message": {"content": ia["t"], "tool_calls": [{"function": {"name": n, "arguments": a}} for n, a in ia["ch"]]}}
    return {"message": {"content": "LIDO." if "Resultados da busca" in corpo["messages"][-1]["content"] else ia["conversa"]}}


modelo._pede = _pede
web.pagina["r"] = [{"title": "Coisa", "content": "Um texto."}]


def diz(c, q, o, ch=None, conversa="Oi!"):
    ia.update(ch=[("pesquisar", {"texto": ch})] if isinstance(ch, str) else ch or [], conversa=conversa)
    busca._lembra.clear(); buscas.clear(); vistas.clear(); web.mexeu.clear()
    p = {"texto": q, "ensaio": False, "voz": "nao", "origem": o}; c.atende(p)
    return p


for o in ("app", "microfone", "alexa"):
    n = o + ": "
    # frase que o codigo sozinho nao reconhece como pergunta
    x = diz(web.nova(), "me fala um pouco do Santos Dumont", o, "Santos Dumont"); certo(n + "a IA pede, a casa pesquisa", buscas == ["Santos Dumont"] and x["resposta"] == "LIDO." and x["pesquisou"] and not x["feito"], (buscas, x["resposta"]))
    certo(n + "a passada que le a internet nao tem ferramenta", "tools" not in vistas[-1] and "Resultados" in vistas[-1]["messages"][-1]["content"])
    x = diz(web.nova(), "quem escreveu Dom Casmurro?", o, "autor de Dom Casmurro"); certo(n + "uma busca so, a que ja vinha", buscas == ["quem escreveu Dom Casmurro"] and x["resposta"] == "LIDO.", (buscas, x["resposta"]))
    c = web.nova(); diz(c, "quem é Ellen Pompeo?", o, "Ellen Pompeo"); x = diz(c, "e quantos anos ela tem?", o, "idade dela"); certo(n + "a IA esqueceu o nome", buscas == ["idade da Ellen Pompeo"] and x["resposta"] == "LIDO.", (buscas, x["resposta"]))
    # nada pessoal sai
    c = web.nova(); diz(c, "minha filha Zuleide nasceu em Pindorama", o); x = diz(c, "qual o signo de quem nasceu em maio?", o, "signo da Zuleide de Pindorama"); certo(n + "nome da familia nao vai junto", not any("Zuleide" in b or "Pindorama" in b for b in buscas), buscas)
    for q, ch in (("quantos anos tem a minha filha?", "idade filha"), ("qual é a senha do meu wifi?", "senha wifi"), ("me fala uma coisa da Ana", "cpf 123 456 789 00"), ("quem é ele?", "quem é ele")):
        x = diz(web.nova(), q, o, ch); certo(n + "nao sai: " + q, not buscas, buscas)
    # pedido da casa nao vira pesquisa, e a ferramenta da casa vence
    for q in ("desliga o computador da sala pra mim", "abaixa essa cortina aí"):
        x = diz(web.nova(), q, o, "computador da sala"); certo(n + "pedido nao vira pesquisa: " + q, not buscas and not x["feito"] and not web.mexeu, (buscas, x["resposta"]))
    x = diz(web.nova(), "tá um breu nessa cozinha, dá uma luz aí", o, [("pesquisar", {"texto": "breu"}), ("luzes", {"acender": ["Cozinha"]})]); certo(n + "a casa vence", not buscas and x["feito"], (buscas, x))
    for a in ({}, {"texto": 5}, {"texto": ""}, "x", None, {"texto": "..."}):
        x = diz(web.nova(), "oi, tudo bem?", o, [("pesquisar", a)]); certo(n + f"argumento ruim: {a}", not buscas and x["resposta"] == "Oi!", (buscas, x["resposta"]))
    # sem pesquisa: avisa
    web.pagina["cai"] = True
    x = diz(web.nova(), "me fala um pouco do Santos Dumont", o, "Santos Dumont", "Foi um inventor."); certo(n + "busca caida, fato: avisa", x["resposta"] == "Não consegui pesquisar agora, mas pelo que sei: Foi um inventor.", x["resposta"])
    x = diz(web.nova(), "me fala um pouco do Santos Dumont", o, "Santos Dumont", "Não sei quem é."); certo(n + "busca caida, nao sabe", x["resposta"] == modelo.NAO_PESQUISEI, x["resposta"])
    web.pagina["cai"] = False; busca._descanso.update(ate=0.0, vazias=0, seguidas=0)
    # a IA esqueceu de pedir: o codigo de antes segura
    x = diz(web.nova(), "quem é Ellen Pompeo?", o, None, "Não tenho informações sobre isso."); certo(n + "seguranca: nao pediu e nao sabe", len(buscas) == 1 and x["resposta"] == "LIDO.", (buscas, x["resposta"]))
x = diz(web.nova(), "existe mesmo um cantor chamado Valdomiro Trancoso?", "app", None, "Não tenho informações sobre ele."); certo("nao sabe e era pergunta: pesquisa", len(buscas) == 1 and x["resposta"] == "LIDO.", (buscas, x["resposta"]))
x = diz(web.nova(), "existe jeito da minha irmã melhorar logo?", "app", None, "Não tenho informações sobre isso."); certo("a mesma coisa, pessoal: nao sai", not buscas, buscas)
x = diz(web.nova(), "qual o elenco de Ainda Estou Aqui?", "app", "elenco de Ainda Estou Aqui"); certo("ainda nao e saida de som", len(buscas) == 1 and not x["feito"], (buscas, x["resposta"]))
web.pagina["cai"] = True; c = web.nova(); diz(c, "qual é a capital da França?", "app", "capital da França", "Paris."); diz(c, "e a da Itália?", "app", "capital da Itália", "Roma."); web.pagina["cai"] = False; busca._descanso.update(ate=0.0, vazias=0, seguidas=0)
certo("sem busca: vai a pergunta inteira, sem o aviso na conversa", vistas[-1]["messages"][-1]["content"] == "qual é a capital da Itália" and "Não consegui pesquisar" not in json.dumps(vistas, ensure_ascii=False) and "Paris." in json.dumps(vistas, ensure_ascii=False), vistas[-1]["messages"][-1])
# "ele" e a pessoa que foi a resposta
for o in ("app", "microfone", "alexa"):
    for q1, r1, q2, sai in (("quem dirigiu o filme Ainda Estou Aqui?", "O filme Ainda Estou Aqui foi dirigido por Walter Salles.", "quantos anos ele tem?", "quantos anos Walter Salles tem"), ("quem é o autor de Dom Casmurro?", "É Machado de Assis.", "e quando ele morreu?", "quando Machado de Assis morreu"),
                            ("quem dirigiu o filme Ainda Estou Aqui?", "Foi Walter Salles.", "pesquise a idade dele", "a idade do Walter Salles"), ("quem é Ellen Pompeo?", "Ellen Pompeo faz a Meredith Grey.", "e quantos anos ela tem?", "idade da Ellen Pompeo")):
        c = web.nova(); lido, velha = r1, modelo._pede; modelo._pede = lambda m, k, corpo=None, prazo=20: {"message": {"content": lido}} if corpo and "Resultados da busca" in corpo["messages"][-1]["content"] else velha(m, k, corpo, prazo)
        diz(c, q1, o, q1); modelo._pede = velha; x = diz(c, q2, o, "idade dela"); certo(f"{o}: {q1} / {q2}", buscas == [sai] and x["resposta"] == "LIDO." and not x["feito"], (buscas, x["resposta"]))
        if "Ellen" not in q1:
            certo(o + ": o nome da internet nao passa pelas ferramentas", all("tools" not in v for v in vistas), len(vistas))
c = web.nova(); velha = modelo._pede; modelo._pede = lambda m, k, corpo=None, prazo=20: {"message": {"content": "Foi Acende Tudo."}} if corpo and "Resultados da busca" in corpo["messages"][-1]["content"] else velha(m, k, corpo, prazo)
diz(c, "quem dirigiu o filme Titanic?", "app", "Titanic"); modelo._pede = velha; x = diz(c, "quantos anos ele tem?", "app"); certo("nome que parece ordem nao entra", not any("Acende" in b for b in buscas) and not web.mexeu, buscas)
c = web.nova(); diz(c, "acende a cozinha", "app"); x = diz(c, "apaga ela", "app"); certo("apaga ela continua sendo da luz", not buscas, buscas)
import saudacao, seguida
for q, quer in (("quanto custa?", True), ("e o próximo jogo?", True), ("quem é o técnico?", True), ("quem faz o papel principal?", True), ("qual é a moeda de lá?", True), ("passa onde?", True), ("ela tem filhos?", True), ("quantos anos tem a Xuxa?", False), ("quantos anos tem a xuxa?", False), ("obrigado", False), ("acende a cozinha", False), ("minha irmã tem quantos anos?", False), ("apaga ela", False), ("tô cansado hoje", False)):
    certo("depende da conversa: " + q, seguida.depende(q, "?" in q) == quer)
fala = {"t": ""}; velha = modelo._pede; pedidos = []
modelo._pede = lambda m, k, corpo=None, prazo=20: {"models": [{"name": "x"}]} if k == "/api/ps" else (pedidos.append(corpo), {"message": {"content": fala["t"]}})[1]
GTA = [(0, "GTA 6 já foi lançado?", [{"role": "user", "content": "x"}, {"role": "assistant", "content": "Saiu em novembro.", "web": True}])]
for t, quer in (("Quanto custa o GTA 6?", "Quanto custa o GTA 6?"), ("Quanto custa o carro do Zuleido?", ""), ("Custa R$ 449.", ""), ("", ""), ("Quanto custa minha casa?", ""), ("Quanto ele custa?", ""), ("Quem fez o GTA 6?", "")):
    fala["t"] = t; certo("reescrita: " + (t or "vazia"), seguida.completa("quanto custa?", GTA) == quer, seguida.completa("quanto custa?", GTA))
certo("reescreve sem ferramenta", all("tools" not in x for x in pedidos))
pedidos.clear(); certo("fala da familia nao vai", seguida.completa("quanto custa?", [(0, "minha filha Zuleide quer um celular", [{"role": "assistant", "content": "Legal."}])]) == "" and not pedidos)
fala["t"] = "Quanto custa o GTA 6?"; seguida.completa("quanto custa?", [(0, "minha filha Zuleide quer um jogo", [{"role": "assistant", "content": "Legal."}]), *GTA]); certo("nem a de antes", "Zuleide" not in json.dumps(pedidos, ensure_ascii=False))
modelo._pede = velha
for q, r, quer in (("quantos anos tem a Xuxa?", "E aí, beleza? Quíron aqui, seu assistente de voz. A Xuxa tem 63 anos.", "A Xuxa tem 63 anos."), ("oi", "Oi! Tudo certo?", "Oi! Tudo certo?"), ("quem é você?", "Olá! Sou o Quíron.", "Olá! Sou o Quíron."), ("qual o filme?", "Tudo Bem é um filme de 1978.", "Tudo Bem é um filme de 1978."), ("x?", "Beleza.", "Beleza.")):
    certo("saudacao: " + r, saudacao.tira(q, r) == quer, saudacao.tira(q, r))
import datas
certo("data que ja passou", datas.marca("GTA 6 já foi lançado?", ["GTA 6 será lançado em 19 de novembro de 2026."], time.strptime("2026-12-23", "%Y-%m-%d")) == (["GTA 6 foi lançado em 19 de novembro de 2026 (já passou)."], datas.AVISO + " Hoje é 23/12/2026, depois de 19/11/2026."))
certo("a mesma data sem o ano", datas.marca("GTA 6 já foi lançado?", ["Chega em 19 de novembro.", "Sai em 19 de novembro de 2026.", "Festa em 20 de novembro."], time.strptime("2026-12-23", "%Y-%m-%d"))[0] == ["chegou em 19 de novembro (já passou).", "saiu em 19 de novembro de 2026 (já passou).", "Festa em 20 de novembro."])
certo("adiado: so a ultima data vai para o passado", datas.marca("GTA 6 já saiu?", ["Está previsto para 26 de maio de 2026.", "Será lançado no dia 19 de novembro de 2026."], time.strptime("2026-12-23", "%Y-%m-%d"))[0] == ["Está previsto para 26 de maio de 2026 (já passou).", "foi lançado no dia 19 de novembro de 2026 (já passou)."])
x = datas.marca("GTA 6 já saiu?", ["GTA 6 chega amanhã: 18 de nov. de 2026 · O jogo chega nesta quinta-feira.", "Lançamento: 19 de novembro de 2026.", "GTA 7: 20 de dez. de 2026 · O próximo chega em 2035."], time.strptime("2026-12-23", "%Y-%m-%d"))
certo("pagina escrita antes: passado", x[0][0] == "GTA 6 chegou: 18 de nov. de 2026 · O jogo chegou." and x[0][2].endswith("chega em 2035."), x[0])
certo("resposta no passado", datas.na_resposta("O GTA 6 chega no dia 19 de novembro. O próximo chega em 2035.", x[1]) == "O GTA 6 chegou no dia 19 de novembro. O próximo chega em 2035." and datas.na_resposta("O filme sai amanhã.", "") == "O filme sai amanhã.")
import memoria
for t, some in (("A França tem 66.783.440 habitantes.", False), ("O CPF é 123.456.789-00.", True), ("Ligue 99999-8888.", True), ("O número é 12345678.", True), ("O seu cpf é 123.456.789", True), ("A senha é essa.", True)):
    m = memoria.Memoria(); m.falou("casa", "pergunta", [{"role": "user", "content": "pergunta"}, {"role": "assistant", "content": t}], True); certo("segredo: " + t, (not m.falas("casa", 300, True)) == some)
m = memoria.Memoria(); m.falou("casa", "o meu numero e 66.783.440", [{"role": "user", "content": "o meu numero e 66.783.440"}], True); certo("numero dito pela pessoa nao fica", not m.falas("casa", 300, True))
for a, q, quer in (("quantos habitantes tem a França?", "e a da Itália?", "quantos habitantes tem a Itália?"), ("qual a capital de Portugal?", "e do Chile?", "qual a capital de Chile?"), ("quantos habitantes tem Curitiba?", "e Londrina?", "quantos habitantes tem Londrina?"), ("quem é o técnico?", "e do Santos?", ""), ("GTA 6 já saiu?", "e quanto custa?", ""), ("o Palmeiras ganhou do Santos?", "e do Flamengo?", "")):
    certo("troca o nome: " + q, seguida.troca(q, a) == quer, seguida.troca(q, a))
certo("data que nao chegou", datas.marca("quando sai o filme?", ["Estreia em 5 de março de 2027."], time.strptime("2026-12-23", "%Y-%m-%d")) == (["Estreia em 5 de março de 2027 (ainda não chegou)."], ""))
certo("quem nao perguntou de data: nao mexe", datas.marca("quem é a Xuxa?", ["Nasceu em 27 de março de 1963."], time.localtime()) == (["Nasceu em 27 de março de 1963."], ""))
c = web.nova(); diz(c, "quantos anos tem a Xuxa?", "app"); diz(c, "obrigado", "app", "idade da Xuxa"); certo("obrigado nao pesquisa de novo", not buscas, buscas)
import idade
IT = ["IBGE: População 2026 214.211.951", "Demografia da Itália: 58,8 milhões", "Itália – Wikipédia: 58,9 milhões", "População da Itália: 58 815 077"]
certo("so as paginas do pais perguntado", busca.do_assunto("a população da Itália", IT) == IT[1:] and busca.do_assunto("a população da Itália", IT[:3]) == IT[:3] and busca.do_assunto("quanto custa pão", IT) == IT)
certo("sem conversa fiada", saudacao.tira("quando ele morreu?", "Tranquilo, pode perguntar o que precisar. Sobre a morte do Machado de Assis, ele faleceu em 1908.") == "Ele faleceu em 1908.")
H = time.strptime("2026-12-23", "%Y-%m-%d")
WS = ["Walter Salles – Wikipédia: Salles nasceu em 12 de abril de 1956, no Rio de Janeiro.", "Walther Moreira Salles – Wikipédia: O embaixador morreu aos 88 anos, no dia 27 de fevereiro de 2001."]
certo("o pai morreu, ele nao", "70 anos" in idade.ajuda("quantos anos Walter Salles tem", WS, H), idade.ajuda("quantos anos Walter Salles tem", WS, H))
certo("quem morreu: sem conta", idade.ajuda("quantos anos tem Ayrton Senna", ["Ayrton Senna – Wikipédia: Ayrton Senna nasceu em 21 de março de 1960. Senna morreu em 1994."], H) == idade.AVISO)
certo("conversa longa cabe na conferencia", {"gta"} <= pesquisa_ia.raizes("palavra " * 90 + "GTA 6"))
for q, resto in (("dá uma olhada no portão", 1), ("dá uma olhada no portão pra mim", 1), ("dá uma olhada na câmera do portão da rua", 1), ("dá uma olhada no portão e levanta ele", 0), ("dá uma olhada no portão e aperta o botão", 0), ("dá uma olhada no portão aperta o botão", 0), ("dá uma olhada no portão e abre ele", 0), ("dá uma olhada no portão e sobe", 0), ("dá uma olhada no portão da rua abrindo ele", 0)):
    x = diz(web.nova(), q, "app"); certo("portao: " + q, ("por segurança" not in x["resposta"]) == bool(resto) and all(f["nome"] in ("camera", "abrir", "ajustar") for f in x["feito"]), (x["resposta"], x["feito"]))
S = modelo.sem_contradizer
AEA = "quem dirigiu o filme Ainda Estou Aqui?"
for q, t, quer in ((AEA, "Poxa, eu não achei quem dirigiu o filme Ainda Estou Aqui nos resultados que eu tenho. Mas olha, o Walter Salles é o diretor dele.", "O Walter Salles é o diretor dele."), (AEA, "Poxa, não achei quem dirigiu o filme Ainda Estou Aqui, mas os resultados mostram que foi o Walter Salles.", "Foi o Walter Salles."),
                   (AEA, "Poxa, não achei quem dirigiu, mas o Selton Mello estrela o filme.", ""), ("quem é o presidente da Zentravox?", "Não achei, mas os resultados mostram que a Zentra vende sofás.", ""), ("quem ganhou o jogo do Flamengo ontem?", "Não achei o jogo de ontem, mas foi o Flamengo em novembro.", ""), ("quem escreveu Zutra?", "Não achei quem escreveu Zutra. Mas olha, o Paulo Coelho tem outros livros.", "")):
    certo("contradiz: " + t, S(q, t) == (quer or t), S(q, t))
certo("os resultados mostram", S("GTA 6 já foi lançado?", "Não achei uma informação sobre o lançamento de GTA 6. Os resultados mostram que ele foi lançado em 19 de novembro de 2026.") == "Ele foi lançado em 19 de novembro de 2026.")
for q, t in (("quem é o presidente da empresa Zentravox?", "Não achei o presidente. Os resultados mostram que a Zentra vende sofás."), ("quem ganhou o jogo do Flamengo ontem?", "Não achei o jogo de ontem. Os resultados mostram que o Flamengo ganhou em novembro.")):
    certo("nao mexe: " + t, S(q, t) == t, S(q, t))
certo("nao achou, e achou", S("GTA 6 já foi lançado?", "Não achou. O GTA 6 saiu em novembro.") == "O GTA 6 saiu em novembro.")
certo("tira o nao achei", S("quem dirigiu o filme Ainda Estou Aqui?", "Poxa, a gente não achou quem dirigiu o filme Ainda Estou Aqui. O resultado que eu encontrei diz que o filme foi dirigido pelo Walter Salles.") == "O resultado que eu encontrei diz que o filme foi dirigido pelo Walter Salles.")
for q, t in (("quem é o presidente da empresa Zentravox?", "Não encontrei o presidente da Zentravox. Os resultados falam da Zentra Móveis e do Walter Salles."), ("quem ganhou o jogo do Flamengo ontem?", "Não achei o jogo de ontem. O Flamengo ganhou do Vasco da Gama em novembro."), ("quem dirigiu o filme X?", "Não achei quem dirigiu. Walter Salles não dirigiu esse filme."), ("quem dirigiu Titanic?", "James Cameron dirigiu Titanic. Não achei mais nada.")):
    certo("nao mexe: " + t, S(q, t) == t, S(q, t))
# 24/12, na tela: ele achou, e mesmo assim comecava com "não achei"
for q, t, quer in (("dra nita no gta 6?", "Poxa, não achei nada sobre a Dra. Nita no GTA 6, mas vi que a Anitta vai interpretar a Dra. Nita no jogo, e ela vai ter música na trilha sonora.", "A Anitta vai interpretar a Dra. Nita no jogo, e ela vai ter música na trilha sonora."),
                   ("pesquise como achar a anitta no radio do gta 6", "Poxa, não achei uma informação direta sobre como acionar a Anitta no rádio do GTA 6, mas os resultados mostram que ela aparece no programa Ask Dr. Nita na rádio The Wipe. Você precisa entrar em um veículo.", "Ela aparece no programa Ask Dr. Nita na rádio The Wipe. Você precisa entrar em um veículo."),
                   ("dra nita no gta 6?", "Não achei informações sobre a Dra. Nita no GTA 6. Os resultados mencionam que a cantora Anitta interpreta a Dra. Nita, apresentadora de rádio no jogo.", "A cantora Anitta interpreta a Dra. Nita, apresentadora de rádio no jogo."),
                   ("em qual rádio a Anitta aparece?", "Não achei a rádio exata, mas vi que ela está na rádio The Wipe.", "Ela está na rádio The Wipe."),
                   ("em qual rádio a Anitta aparece?", "Não achei a rádio, mas vi que a Anitta gravou o jogo.", ""), ("quanto a Anitta ganhou no GTA 6?", "Não achei quanto a Anitta ganhou, mas vi que a Anitta está no GTA 6.", ""), ("quando a Anitta gravou o GTA 6?", "Não achei nenhuma informação sobre quando a Anitta gravou o GTA 6. Os resultados dizem que a Anitta está no jogo.", ""),
                   ("GTA 6 roda no PS4?", "Não achei nada sobre o GTA 6 no PS4, mas os resultados mostram que não sai para PC.", ""), ("receita de zentravox", "Não achei nada, mas vi que existe bolo de cenoura.", ""), ("dra nita no gta 6?", "A Dra. Nita é a Anitta, mas os resultados dizem pouco.", "")):
    certo("direto: " + q + " / " + t[:40], S(q, t) == (quer or t), S(q, t))
for q, conta in (("dra nita no gta 6?", True), ("como ouvir anitta no gta 6", True), ("quanto custa o GTA 6?", False), ("quem dirigiu o filme?", False), ("que dia lança o GTA 6?", False)):
    certo("instrucao: " + q, bool(modelo.DADO_CERTO.search(modelo.plano(q))) != conta)
modelo._pede = lambda m, k, corpo=None, prazo=20: {"models": [{"name": "x"}]} if k == "/api/ps" else {"message": {"content": fala["t"]}}
fala["t"] = "Em qual rádio a Anitta aparece no GTA 6?"
for q in ("em qual radio pesquise?", "em qual radio, pesquise", "pesquisa em qual radio"):
    certo("o pesquise nao derruba: " + q, seguida.completa(q, [(0, "como ouvir anitta no gta 6", [{"role": "assistant", "content": "A Anitta está em uma rádio do GTA 6."}])]) == fala["t"])
# 24/12, na tela: "qual radio?" foi parar em radio FM, e "como acho ela no jogo?" saiu inventado, sem procurar
AN = [(0, "anitta tá no gta 6?", [{"role": "user", "content": "x"}, {"role": "assistant", "content": "A Anitta está no GTA 6 como a Dra. Nita, " + "que dá dicas em um podcast fictício no jogo, " * 6 + "e tem uma música.", "web": True}])]
for q, t, quer in (("qual radio?", "Qual rádio a Anitta apresenta no GTA 6?", 1), ("mas me diz como acho ela no jogo?", "Como achar a Anitta no jogo?", 1), ("certeza? eu queria achar a radio que tem a dr nita", "Em qual rádio está a Dra. Nita no GTA 6?", 1), ("qual música?", "Qual é a música da Anitta no GTA 6?", 1),
                   ("qual radio?", "Qual rádio a Shakira apresenta no GTA 6?", 0), ("qual radio?", "Qual emissora famosa contratou a Anitta?", 0)):
    fala["t"] = t; certo("reescrita: " + t, seguida.completa(q, AN) == (t if quer else ""), seguida.completa(q, AN))
for q, quer in (("certeza? eu queria achar a radio que tem a dr nita", True), ("quero saber a radio", True), ("mas me diz como acho ela no jogo?", True), ("tem certeza?", True), ("quero achar meu celular", False), ("quero ouvir Evidências", False), ("eu quero dormir", False)):
    certo("depende: " + q, seguida.depende(q, "?" in q) == quer)
certo("junta com a anterior", seguida.junta("mas me diz como acho ela?", "anitta tá no gta 6?") == "como acho ela, sobre anitta tá no gta 6?" and seguida.junta("qual?", "quantos anos tem minha filha?") == "" and seguida.junta("e a minha senha?", "x") == "")
import texto
for a, b in (("certeza? eu qria achar a radio q tem a dr nita", "certeza? eu queria achar a radio que tem a dr nita"), ("vc sabe oq é isso", "você sabe o que é isso"), ("toca Q do Seu Jorge", "toca Q do Seu Jorge"), ("n-gram e d'n e p.q.", "n-gram e d'n e p.q."), ("n acende", "não acende")):
    certo("por extenso: " + a, texto.por_extenso(a) == b, texto.por_extenso(a))
modelo._pede = velha
certo("sem o pesquise nada some", [seguida.MANDOU.sub("", x) for x in ("quem pesquisa o câncer?", "pesquisa bolo de cenoura", "pesquise")] == ["quem pesquisa o câncer?", "pesquisa bolo de cenoura", "pesquise"])
import regras
certo("olhar o portao nao e abrir", all("segurança" not in str(regras.entende(q, [], {})) for q in ("dá uma olhada no portão pra mim", "dá uma espiada no portão")))
certo("abrir o portao segue recusado", all("segurança" in str(regras.entende(q, [], {})) for q in ("abre o portão", "dá uma olhada no portão e abre ele", "dá uma aberta no portão", "destranca a porta", "fecha o portão")), [regras.entende(q, [], {}) for q in ("abre o portão", "dá uma olhada no portão e abre ele", "dá uma aberta no portão", "destranca a porta", "fecha o portão")])
c = web.nova(); diz(c, "quem pintou a Mona Lisa?", "app"); velha = modelo._pede
modelo._pede = lambda m, k, corpo=None, prazo=20: {"message": {"content": "Quem ganhou o jogo de ontem?"}} if corpo and "reescreve" in corpo["messages"][0]["content"] else velha(m, k, corpo, prazo)
x = diz(c, "quem ganhou o jogo de ontem?", "app"); modelo._pede = velha; certo("falta o time: ainda pergunta", x["pergunta"] and "time" in x["resposta"] and not buscas, (buscas, x["resposta"]))
certo("a ferramenta nao aciona nada", "pesquisar" not in pedido.passo_de_fora.__globals__["FORA"] and json.dumps(pesquisa_ia.FERRAMENTA))
print(web.certas, "certas,", web.erros, "erradas", flush=True); os._exit(web.erros > 0)
