"""Quando ele pesquisa sozinho, "pesquise" solto, nunca dizer que nao tem internet, e ensaio fora da memoria. python testes/quiron/busca_prova.py
   python3 testes/quiron/busca_prova.py ia      IA de verdade, busca de mentira      real   IA e busca de verdade, em ensaio (2 ou 3 buscas)"""
import json
import os
import sys
import tempfile
import time

qual, sys.argv[1:] = (sys.argv[1:] or [""])[0], []
if qual == "real":
    reserva = os.environ.get("QUIRON_RESERVA", "")
import web  # noqa: E402
import busca  # noqa: E402
import memoria  # noqa: E402
import modelo  # noqa: E402
import pedido  # noqa: E402

if qual == "real":
    del os.environ["QUIRON_BUSCA"]      # web.py aponta para a busca de mentira
certo, buscas = web.certo, web.buscas
LINCOLN, NEM = "quem é lincoln atriz de grey's anatomy quantos anos ela tem", "quem é nem pompeu pode pesquisar"
CASO = (LINCOLN, "pesquise", "pode pesquisar")
ELENCO = [{"title": "Ellen Pompeo", "content": "Ellen Pompeo, atriz de 57 anos, é a Meredith Grey de Grey's Anatomy. Nasceu em 10 de novembro de 1969."}, {"title": "Elenco de Grey's Anatomy", "content": "Ellen Pompeo, Chandra Wilson e James Pickens Jr. são do elenco."}]


def diz(c, q, origem="alexa", ensaio=False):
    p = {"texto": q, "ensaio": ensaio, "voz": "nao", "origem": origem, "conversa": "a"}; c.atende(p); qual == "real" or busca._lembra.clear()
    return p


if qual != "real":
    web.pagina["r"] = ELENCO; busca._lembra.clear()
if not qual:
    fala = {"t": "", "web": "É a Ellen Pompeo, de 57 anos."}
    vistas = []

    def _pede(metodo, caminho, corpo=None, prazo=20):
        if caminho == "/api/ps":
            return {"models": [{"name": "falso"}]}
        vistas.append(corpo)
        return {"message": {"content": fala["web"] if "Resultados da busca" in corpo["messages"][-1]["content"] else fala["t"]}}
    modelo._pede = _pede
    for origem in ("alexa", "microfone"):
        for nega in ("Não tenho informações sobre isso.", "Eu não tenho acesso à internet para pesquisar coisas.", "Não sei quem é.", "Desconheço essa pessoa.", "Vou pesquisar isso para você."):
            fala["t"] = nega
            for q in (LINCOLN, "quem é Ellen Pompeo?", "você sabe quem é Ellen Pompeo?", "quero saber quantos anos tem a Ellen Pompeo", "como funciona um motor flex?", "o que é um buraco negro?"):
                buscas.clear(); c = web.nova(); x = diz(c, q, origem); certo(f"pesquisa sozinho: {origem} {q} / {nega}", len(buscas) == 1 and x["resposta"] == fala["web"], (buscas, x["resposta"]))
            buscas.clear(); web.pagina["cai"] = True; x = diz(web.nova(), LINCOLN, origem); web.pagina["cai"] = False; busca._descanso.update(ate=0.0, vazias=0); certo("busca caida: " + nega, x["resposta"] == "A pesquisa não respondeu agora.", x["resposta"])
        fala["t"] = "Oi, tudo bem!"
        for q in ("pesquise", "Pode pesquisar.", "procura aí", "então pesquisa pra mim", "Pesquise isso na internet", "não, pesquise", "faz uma pesquisa"):
            c = web.nova(); buscas.clear(); x = diz(c, q, origem); certo(f"{origem}: {q} sem pergunta antes", x["resposta"] == modelo.QUE_BUSCO and x["pergunta"] and not buscas, (x["resposta"], buscas))
            x = diz(c, "quem é a atriz principal de Grey's Anatomy hoje em dia", origem); certo("e a resposta vai para a busca", len(buscas) == 1 and "Grey" in buscas[0], buscas)
            c = web.nova(); fala["t"] = "Lincoln é um presidente."; diz(c, "me explica quem foi o Lincoln?", origem); diz(c, "quem é Ellen Pompeo?", origem); buscas.clear(); x = diz(c, q, origem); certo(f"{origem}: {q} busca a pergunta anterior", buscas == ["quem é Ellen Pompeo"] and x["resposta"] == fala["web"], (buscas, x["resposta"]))
            buscas.clear(); x = diz(c, q, origem); certo("insistiu: a mesma pergunta", buscas == ["quem é Ellen Pompeo"], buscas)
        c = web.nova(); diz(c, "pesquise", origem); buscas.clear(); x = diz(c, "deixa pra lá", origem); certo("desistiu", x["resposta"] == "Certo." and not buscas, x)
        for sim in ("sim", "Pode.", "quero", "isso", "sim, por favor", "claro que sim", "pode sim"):
            c = web.nova(); diz(c, "pesquise", origem); buscas.clear(); x = diz(c, sim, origem); certo(f"{origem}: {sim} nao e assunto", x["resposta"] == modelo.QUE_BUSCO and x["pergunta"] and not buscas, (buscas, x["resposta"]))
            x = diz(c, "Ellen Pompeo", origem); certo("e depois o assunto vale", buscas == ["Ellen Pompeo"], buscas)
        for nega in ("Não tenho informações sobre isso.", "Eu não tenho a capacidade de pesquisar na internet."):      # o caso relatado, na mesma conversa
            c = web.nova(); fala["t"] = nega
            for q in CASO:
                buscas.clear(); x = diz(c, q, origem); certo(f"{origem}: caso relatado: {q}", len(buscas) == 1 and "lincoln" in buscas[0] and x["resposta"] == fala["web"], (buscas, x["resposta"]))
        fala["t"] = "Oi, tudo bem!"
        for q in (NEM, "quem é nem pompeu, pesquisa aí", "quem é nem pompeu? pesquise"):
            buscas.clear(); x = diz(web.nova(), q, origem); certo(f"{origem}: {q}", len(buscas) == 1 and buscas[0].strip("?") == "quem é nem pompeu", buscas)
        for q in ("você tem acesso à internet?", "você tem internet?", "tem internet?", "você consegue pesquisar na internet?", "Quíron, você pode acessar a internet?"):
            x = diz(web.nova(), q, origem); certo(q, x["resposta"].startswith("Tenho sim") and x["pergunta"], x["resposta"])
        # quem e "ela": a pergunta de antes, so se for pergunta sobre o mundo
        fala["t"] = "Não sei."; c = web.nova(); diz(c, "quem é Ellen Pompeo?", origem); buscas.clear(); diz(c, "e quantos anos ela tem?", origem); certo("ela, com a pergunta de antes", len(buscas) == 1 and buscas[0].startswith("quem é Ellen Pompeo"), buscas)
        c = web.nova(); diz(c, "minha filha nasceu ontem", origem); buscas.clear(); diz(c, "quantos anos ela tem?", origem); diz(c, "pesquise", origem); certo("assunto da pessoa nao sai", not buscas, buscas)
        fala["t"] = "Eu não tenho acesso à internet."
        for q in ("estou triste", "minha senha é boa?", "conta uma piada"):
            buscas.clear(); x = diz(web.nova(), q, origem); certo("nunca nega a internet, nem pesquisa a conversa: " + q, not busca.SEM_NET.search(pedido.plano(x["resposta"])) and not buscas, x["resposta"])
    # nada achado: mais uma tentativa, com a pergunta anterior, e so se aparecer um nome quase igual
    velha, le = busca._pede, []
    busca._pede = lambda q, f, prazo: (le.append(q) or ([f"{x['title']}: {x['content']}" for x in ELENCO] if "grey" in q.lower() else ["Loja Nem: moda feminina."]), 0)
    guarda_ia = modelo._pede
    modelo._pede = lambda m, k, corpo=None, prazo=20: {"models": [{"name": "falso"}]} if k == "/api/ps" else {"message": {"content": "É a Ellen Pompeo." if "mal ouvido" in corpo["messages"][-1]["content"] else "Não encontrei nada."}}
    c = web.nova(); diz(c, LINCOLN); le.clear(); x = diz(c, NEM); certo("nome mal ouvido, com o assunto de antes", len(le) == 2 and le[0] == "quem é nem pompeu" and "grey" in le[1] and "Ellen Pompeo" in x["resposta"], (le, x["resposta"]))
    c = web.nova(); le.clear(); x = diz(c, NEM); certo("sem assunto antes: uma busca so", len(le) == 1 and "Não encontrei" in x["resposta"], le)
    c = web.nova(); diz(c, LINCOLN); le.clear(); x = diz(c, "quem é Belarmino Sardinha?"); certo("nome sem parecido: diz que nao achou", "Não encontrei" in x["resposta"], (le, x["resposta"]))
    busca._pede, modelo._pede = velha, guarda_ia
    for q, quer in (("quem é nem pompeu", "Ellen Pompeo"), ("quem é Ellen Pompeo", ""), ("quem é Marilda Prado", ""), ("quem pintou a Mona Lisa", "")):
        certo("nome parecido: " + q, busca.parecido(q, [f"{x['title']}: {x['content']}" for x in ELENCO]) == quer, busca.parecido(q, [f"{x['title']}: {x['content']}" for x in ELENCO]))
    c = web.nova(); certo("no texto da IA nao ha 'sem internet'", "não tem internet" not in modelo.PAPO + modelo.PAPEL)
    # memoria: ensaio nao entra, e a de antes e limpa sem perder o resto
    arq = tempfile.mkdtemp() + "/m.json"; fala["t"] = "Que bom!"; c = web.nova(); c.agir.memoria = memoria.Memoria(arq)
    diz(c, "eu torço para o time azul"); diz(c, "isto foi um ensaio", ensaio=True)
    certo("ensaio fora do disco", "ensaio" not in open(arq, encoding="utf8").read() and "time azul" in open(arq, encoding="utf8").read())
    vistas.clear(); diz(c, "conta uma piada"); certo("conversa de verdade nao ve o ensaio", "isto foi um ensaio" not in json.dumps(vistas)); vistas.clear(); diz(c, "conta outra piada", ensaio=True); certo("outro ensaio ve", "isto foi um ensaio" in json.dumps(vistas))
    d = json.load(open(arq, encoding="utf8")); t = time.time()
    d["papo"]["alexa"] += [[t - 90, "teste antigo", [{"role": "user", "content": "teste antigo"}, {"role": "assistant", "content": "ok"}]], [t - 60, "pesquise algo", [{"role": "user", "content": "pesquise algo"}, {"role": "assistant", "content": "Eu não tenho acesso à internet para pesquisar coisas."}]]]
    d["feitos"].append([t - 60, "alexa", "pesquise algo", "x"]); json.dump(d, open(arq, "w", encoding="utf8")); m = memoria.Memoria(arq); certo("limpa so os dois", [x[1] for x in m.papo["alexa"]] == ["eu torço para o time azul", "conta uma piada"], m.papo); certo("e no disco", "teste antigo" not in open(arq, encoding="utf8").read())
else:
    if qual == "real":
        busca.RESERVA = reserva
    c = web.nova()
    if qual == "real":
        import lugares
        certo("a busca e a da casa", not lugares.busca()[0].startswith("127."), "busca de mentira"); le, sai = busca._pede, []

        def _pede(q, f, prazo):
            t = time.monotonic(); r = []
            try:
                r = le(q, f, prazo); return r
            finally:
                sai.append(q); print(f"   busca: {q} {f} -> {len(r[0]) if r else 'falhou'} resultados em {time.monotonic() - t:.1f} s", flush=True)
        busca._pede = _pede
    for q in (*CASO, NEM, "você tem acesso à internet?") if qual == "ia" else CASO:
        buscas.clear(); t = time.monotonic(); x = diz(c, q, ensaio=qual == "real"); print(f"{time.monotonic() - t:.1f} s | {q} -> {x['resposta']} | pesquisou={x.get('pesquisou')}", flush=True)
        certo(q, x.get("pesquisou") or "acesso" in q and x["resposta"].startswith("Tenho"), x["resposta"]); certo("nao nega a internet", not busca.SEM_NET.search(pedido.plano(x["resposta"])))
    certo("nada da casa foi acionado", not web.mexeu, web.mexeu)
    if qual == "ia":
        for q in ("quem é a atriz Marilda Quintanilha Prado?", "quantos anos tem o ator Belarmino Costa Sardinha?", "você sabe quem ganhou o último Oscar?", "quanto custa um Fusca?", "quem pintou a Mona Lisa?", "oi, tudo bem?", "tô triste hoje", "conta uma piada"):
            buscas.clear(); x = diz(web.nova(), q); print(q, "->", x["resposta"][:160], "| buscas", len(buscas), flush=True); certo(q, not busca.SEM_NET.search(pedido.plano(x["resposta"])), x["resposta"])
print(web.certas, "certas,", web.erros, "erradas", flush=True); os._exit(web.erros > 0)
