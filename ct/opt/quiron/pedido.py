"""Um pedido do comeco ao fim: ouvir, entender, pensar (so se precisar), agir e falar, com o tempo de cada etapa."""
import re
import time

import ajustes
import assunto
import clima
import busca
import luzes as L
import memoria
import modelo
import opcoes
import regras
import saudacao
import seguida
import wyoming
from ferramentas import DE_CASA, MAXIMO, SO_REGRA, Invalida, passo_de_fora, valida
from tropecos import Tropecos
from texto import arruma, chave, palavras, plano, por_extenso, quarto

LEMBRA, VOLTAS = 300, 4      # o que a IA ve ao escolher uma ferramenta: so o assunto de agora (com mais, ela erra). A conversa ve tudo o que memoria.py guarda
VALE = 30      # segundos que uma pergunta nossa espera resposta
ECO = re.compile(r"^(?:\W*palavras\b(?:\s*[,:.]+|\s*$))+\s*(?:(?:luz da cozinha, luz do quarto|spot, soundbar).*)?", re.I | re.S)      # audio confuso: o Whisper repete a lista de dicas dele ("Palavras: spot, soundbar...")
SO_EM_CASA = "Isso só dá para pedir direto na caixinha."
NAO_SEI_FAZER = "Isso eu ainda não sei fazer."
NADA = "Não entendi. Pode dizer de outro jeito?"
SEM_ESSA_LUZ = "Não achei essa luz."
NA_TELA = re.compile(r"\b(na tela|google|youtube|imagens?|fotos?|videos?)\b|^(?:bota|coloca)\b")
NAO_QUERO = re.compile(r"(?:nada|nao|deixa|esquece|cancela|deixa pra la|nada nao|nao precisa)(?: (?:nao|obrigad[ao]|pra la))*")
TOCA_ESSA = re.compile(r"(?:sim|isso|pode|claro|quero|ok|uhum|aham|beleza|ta bom|ta|toca|toque|tocar|bota|coloca|poe)(?: (?:essa|esse|esta|ela|sim|mesmo|mesma|entao|ai|pode|ser|toca|toque|tocar|colocar|por favor|quero))*")      # "Toco essa?" "Toque entao!"
SO_SIM = re.compile(r"(?:(?:sim|pode|podes|quero|isso|claro|ok|ta|bom|bem|beleza|uhum|aham|vai|por favor|ai|mesmo|eu|que|quiron)(?: |$))+")



def _de_quem(p):
    """Assunto e pergunta aberta sao de uma origem e, dentro dela, de uma conversa. A permissao e sempre pela origem."""
    return p.get("origem", "") + ("|" + p["conversa"] if p.get("conversa") else "")


def _de_onde(p):
    """A memoria: a da caixinha (microfone, app) e a da Alexa, cada uma seguindo de uma chamada para a outra."""
    o = p.get("origem", "")
    return "casa" if o in DE_CASA else o if o == "alexa" else _de_quem(p)


class Conversa:
    def __init__(self, agir, avisa=lambda p: None, toca_som=None, pensa=modelo.pensa, ouve=wyoming.transcreve, fala=wyoming.fala):
        self.quem = {}      # nome, jeito e instrucoes da IA (quem.py): so servem para conversar
        self.agir, self.avisa, self.toca_som, self.pensa, self.ouve, self.voz = agir, avisa, toca_som, pensa, ouve, fala
        self.tropecos = Tropecos()
        self.ditas = {}      # quem -> [(quando, frase, ensaio)]: as ultimas, so na memoria do programa, para saber de quem e "dela"
        self.pendentes = {}      # origem -> (pergunta, ate quando, feita em ensaio)

    def _etapa(self, p, nome, f, *a, **k):
        p["fase"] = nome; self.avisa(p)
        ini = time.monotonic()
        try:
            return f(*a, **k)
        finally:
            p["tempos"][nome] = p["tempos"].get(nome, 0) + round((time.monotonic() - ini) * 1000)

    def atende(self, p):
        self._atende(p)
        m = self._tropecou(p)
        if m:
            self.tropecos.anota({"microfone": "Voz", "alexa": "Alexa"}.get(p.get("origem"), "App"), p["texto"], p["resposta"], m); self.avisa(p)

    def _tropecou(self, p):
        """O motivo, se a frase nao foi entendida ou o pedido nao deu certo. Conversa, pesquisa e o que e proibido de proposito nao contam."""
        if p.get("ensaio") or p.get("conversa") == "trava" or not palavras(p.get("texto", "")):
            return ""
        ruins = [f for f in p["feito"] if not f["ok"]]
        return ("Não entendi" if p["resposta"] == NADA else "Ainda não sei fazer" if p["resposta"] == NAO_SEI_FAZER else "Não deu certo" if ruins else "A IA estava fora do ar" if p["erro"] and not p["erro"].startswith("voz")
                else "Não achei" if p["via"] and not p.get("pesquisou") and "Não achei" in p["resposta"]
                else "Não consegui fazer" if p["via"] == "modelo" and not p["feito"] and not p["pergunta"] and not p.get("pesquisou") and modelo.PEDIU.search(plano(p["texto"])) and modelo.RECUSA.search(plano(p["resposta"])) and not modelo.PERGUNTA.search(plano(p["texto"])) else "")

    def _atende(self, p):
        """p: {"texto"} ou {"pcm", "rate"}; "ensaio": nao aciona nada; "voz": "nao" | "gera" | "toca"."""
        p.update(fase="", pergunta=False, tempos={"ouvir": p.pop("ouvido")} if "ouvido" in p else {}, via="", feito=[], resposta="", erro="")
        if p.get("pcm"):
            try:
                p["texto"] = self._etapa(p, "ouvir", self.ouve, p.pop("pcm"), p.pop("rate", 16000))
            except (OSError, ValueError) as e:
                p.pop("pcm", None)
                return self._fim(p, "Não consegui ouvir: a transcrição está fora do ar.", type(e).__name__)
        if p.get("audio"):
            p["texto"] = ECO.sub("", p["texto"])
        if not palavras(p.get("texto", "")):
            return self._fim(p, "Não ouvi nada.")
        ensaio = p.get("ensaio", False)
        ls = self.agir.motor.lista()
        dito = quarto(por_extenso(p["texto"]), ls)
        pendente = self._pendente(_de_quem(p), ensaio)
        sabe = self._da_memoria(p, dito)
        if sabe:
            p["via"] = "regra"
            return self._fim(p, sabe)
        limpa = plano(" ".join(palavras(dito)))
        if busca.TEM_NET.fullmatch(limpa):
            p["via"] = "regra"
            return self._fim(p, "Tenho sim, eu pesquiso na internet. " + self._pergunta(p, {"pergunta": modelo.QUE_BUSCO, "web": "{}", "livre": True}))
        if pendente and pendente.get("livre") and NAO_QUERO.fullmatch(limpa):
            p["via"] = "regra"
            return self._fim(p, "Certo.")
        if pendente and pendente.get("livre") and SO_SIM.fullmatch(limpa):      # "o que voce quer que eu pesquise?" "sim": falta o assunto
            p["via"] = "regra"
            return self._fim(p, self._pergunta(p, pendente))
        if pendente and "de_quem" in pendente:
            if SO_SIM.fullmatch(limpa):
                p["via"] = "regra"
                return self._fim(p, self._pergunta(p, pendente))
            if NAO_QUERO.fullmatch(limpa):
                p["via"] = "regra"
                return self._fim(p, "Certo.")
            # so um nome responde; um pedido novo segue o caminho dele
            if len(limpa.split()) <= 6 and not modelo.PEDIU.search(limpa) and not busca.PERGUNTA.search(limpa) and not assunto.MANDA.match(limpa) and not assunto.PRONOME.search(limpa) and self._entende(dito, ls) is None and (a := assunto.resposta(dito)):
                dito = assunto.completa(pendente["de_quem"], a)
            pendente = None
        da_pessoa = ""
        if assunto.falta(dito):      # "pesquise a idade dela": de quem se falava agora ha pouco
            if a := self._quem_foi(p, dito) or assunto.recente(self._ditas(p), dito):
                dito = assunto.completa(dito, a)
            else:
                p["via"] = "regra"
                return self._fim(p, self._pergunta(p, {"pergunta": assunto.pergunta(dito), "de_quem": dito}))
        elif busca.PERGUNTA.search(re.sub(r"^(?:e|mas|entao) ", "", re.sub(busca.CHAMA, "", limpa))) and (a := self._quem_foi(p, dito)):      # "quem dirigiu o filme?" "Walter Salles." "quantos anos ele tem?"
            dito = re.sub(r"^(?:e|mas|então) ", "", assunto.completa(dito, a), flags=re.I); da_pessoa = arruma(dito)
        elif not pendente and not busca.no_fim(arruma(dito)) and not busca.SO_ISSO.fullmatch(limpa) and (r := self._continua(p, dito, ls)):      # "GTA 6 ja saiu?" "quanto custa?"
            dito = r; da_pessoa = arruma(dito)
        self._anota(p, dito)
        limpa = plano(" ".join(palavras(dito)))
        agora = busca.no_fim(arruma(dito))      # "quem e fulano, pode pesquisar"
        if busca.SO_ISSO.fullmatch(limpa):      # "pesquise": a pergunta de antes, desta mesma conversa
            agora = busca.da_conversa([q for _, q, _ in self.agir.memoria.falas(_de_onde(p), LEMBRA, p.get("ensaio", False))])
            if not agora:
                p["via"] = "regra"
                return self._fim(p, self._pergunta(p, {"pergunta": modelo.QUE_BUSCO, "web": "{}", "livre": True}))
        agora = agora or da_pessoa      # nome que veio da internet: direto para a busca, sem passar perto das ferramentas
        passos = None if agora else self._etapa(p, "entender", self._entende, dito, ls, pendente)
        p["via"] = "regra"
        pesquisa = agora or (pendente["web"].format(re.sub(r"^(?:em|de|do|da|no|na|para|pra) ", "", " ".join(dito.split()).strip(" .!?"), flags=re.I)) if pendente and "web" in pendente and passos is None and (len(palavras(dito)) <= 6 or pendente.get("livre")) else "")
        # "pesquisa X" responde aqui mesmo, com o que achou. Em casa, so abre na tela quem pede a tela, o Google, o YouTube ou imagens
        na_regra = bool(passos) and passos[0].get("faz", ("",))[0] == "ajustar" and passos[0]["faz"][1].get("o_que") == "pesquisar"
        if p.get("origem", "") not in DE_CASA or not NA_TELA.search(limpa) and (na_regra or passos is None and assunto.MANDA.match(limpa) and re.search(r"\bpesquis|\bna (?:internet|web)\b", limpa)):
            pesquisa = pesquisa or busca.pedida(arruma(dito))
        if passos is None and not pendente and (antes := self.agir.memoria.falas(_de_onde(p), LEMBRA)):
            dito = clima.continua(dito, antes[-1][1]) or dito      # "e em Londrina?", "e no sabado?"
        casa = clima.da_casa() if clima.le(dito) else None      # com a cidade da casa escolhida, nao pergunta qual
        if not pesquisa and passos is None and not casa and busca.serve(dito)[0] and (falta := busca.falta(dito)):
            passos = [{"pergunta": falta[0], "web": arruma(dito) + falta[1]}]
        if pesquisa:
            passos = None
            dito = pesquisa if agora or pendente and "web" in pendente else dito
        if passos is None or regras.incerta(passos):
            tudo, papo = (self.agir.memoria.falas(_de_onde(p), t, ensaio) for t in (memoria.DIA, LEMBRA)); papo = papo[-VOLTAS:]
            def procurando():
                if not p.get("procurando"):
                    p["procurando"] = True; self.avisa(p)
            modelo.ao_pesquisar = procurando
            try:
                r = self._etapa(p, "pensar", self.pensa, dito, ls, antes=[m for *_, ms in papo for m in ms], papo=not pendente, **({"lembra": [m for *_, ms in tudo for m in ms]} if len(tudo) > len(papo) else {}), **({"meus": ms} if (ms := self._meus()) else {}), **({"pontos": ps} if (ps := self._pontos()) else {}), **({"pesquisa": pesquisa} if pesquisa else {}), **({"quem": self.quem} if any(self.quem.values()) else {}))
                p["pesquisou"] = bool(r.get("web"))
                if "marca" in p:      # veio do microfone: a tela mostra de onde saiu a resposta
                    p["cartao"] = r.get("cartao") or {}
                    if r.get("texto") in (modelo.NAO_PESQUISEI, modelo.SEM_PREVISAO):
                        p["cartao"] = {"tipo": "sem", "net": busca.tem_net(), "tempo": r["texto"] == modelo.SEM_PREVISAO}
                        r["texto"] = r["texto"] if p["cartao"]["net"] else modelo.SEM_INTERNET      # a fala e a tela contam o mesmo motivo
                r["texto"] = saudacao.tira(p["texto"], r.get("texto", ""))
                da_ia = self._do_modelo(dito, r, ls, papo[-1][1] if papo else "")
                if passos is None or da_ia != [{"diz": NADA}]:
                    fora = [m[1] for x in passos or [] if (m := re.fullmatch(r"Não achei a luz (\w+)\.", x.get("diz", ""))) and re.search(rf"\b[ao] {plano(m[1])}\b|\b[dn][ao] {plano(m[1])}\b", plano(dito))]
                    if fora and any("luzes" in x for x in da_ia) and not any("Não achei" in x.get("diz", "") for x in da_ia):      # a IA fez o resto e nao contou o que faltou
                        da_ia.append({"diz": f"Não achei nenhuma luz com o nome {L.lista(fora)}."})
                    p["via"], passos = "modelo", da_ia
            except (OSError, ValueError, KeyError, IndexError) as e:
                if passos is None:
                    p["via"] = "modelo"
                    return self._fim(p, "Não entendi, e a IA está fora do ar. Pedidos simples continuam funcionando.", type(e).__name__)
        ditos = self._etapa(p, "agir", self._age, p, passos)
        self._fim(p, " ".join(dict.fromkeys(ditos)) or NADA)
        self._guarda(p, dito)

    def _continua(self, p, dito, ls):
        """A pergunta com o assunto da conversa, se ela depende dele e a fala anterior era sobre o mundo."""
        l = self.agir.memoria.falas(_de_onde(p), LEMBRA, p.get("ensaio", False))
        if not l or not (busca.pode(l[-1][1]) or any(m.get("web") for m in l[-1][2])) or not seguida.depende(dito, "?" in p["texto"]) or clima.le(dito) or clima.continua(dito, l[-1][1]) or self._entende(dito, ls) is not None:
            return ""
        r = self._etapa(p, "pensar", seguida.completa, dito, l)
        if not r and any(m.get("web") for m in l[-1][2]) and not (assunto.PRONOME.search(plano(dito)) and assunto.recente([l[-1][1]], dito)):      # "ela" com o nome dito antes: o caminho de sempre poe o nome
            r = seguida.junta(dito, l[-1][1])
        return "" if plano(arruma(r)) == plano(arruma(dito)) or busca.falta(r) else r      # nada mudou, ou ainda falta o time ou a cidade: segue o caminho de sempre, que pergunta

    def _quem_foi(self, p, dito):
        """A pessoa que foi a ultima resposta, se a frase fala de "ele" ou "ela"."""
        t = plano(dito)
        l = self.agir.memoria.falas(_de_onde(p), LEMBRA, p.get("ensaio", False))[-1:]
        if not l or not assunto.ELE.search(t) or busca.DAQUI.search(re.sub(busca.CHAMA, "", plano(arruma(dito)))) or assunto.FAMILIA.search(t) or modelo.PEDIU.search(t) or modelo.DA_CASA.search(t):
            return None
        a = assunto.da_resposta(l[0][1], " ".join(m.get("content") or "" for m in l[0][2] if m.get("role") == "assistant"))
        return None if a and (modelo.PEDIU.search(plano(a[1])) or modelo.DA_CASA.search(plano(a[1]))) else a

    def _anota(self, p, dito):
        if p.get("conversa") == "trava" or memoria.SEGREDO.search(plano(dito)):
            return
        k = _de_onde(p)
        self.ditas[k] = [*[x for x in self.ditas.get(k, []) if time.time() - x[0] < LEMBRA], (time.time(), dito, bool(p.get("ensaio")))][-8:]

    def _ditas(self, p):
        """As falas recentes desta origem, com as que so abriram algo na tela. O que foi dito em ensaio so vale em ensaio."""
        k, e, desde = _de_onde(p), bool(p.get("ensaio")), time.time() - LEMBRA
        l = {q: t for t, q, _ in self.agir.memoria.falas(k, LEMBRA, e)}
        l.update({q: t for t, q, era in self.ditas.get(k, []) if t > desde and (e or not era)})
        return sorted(l, key=l.get)

    def _guarda(self, p, dito):
        """O assunto da conversa. Acao de lampada entra como chamada, para a IA nao aprender a dizer que fez sem fazer; as outras nao entram."""
        m, quem = self.agir.memoria, _de_onde(p)
        luz = [f["args"] for f in p["feito"] if f["nome"] == "luz"]
        if p["resposta"] == NADA or p.get("conversa") == "trava":      # "trava": a porta da Alexa conferindo as proibicoes
            return
        if not p.get("ensaio"):
            m.fez(quem, p["texto"], p["resposta"])
        if p["feito"] and not luz or len(palavras(dito)) < 2:
            return
        ms = [{"role": "user", "content": dito}]
        if luz:
            a = {k: [n.strip() for x in luz if x["ligar"] == liga for n in x["nome"].split(",")] for k, liga in (("acender", True), ("apagar", False))}
            ms += [{"role": "assistant", "content": "", "tool_calls": [{"function": {"name": "luzes", "arguments": {k: v for k, v in a.items() if v}}}]}, {"role": "tool", "tool_name": "luzes", "content": "feito"}]
        else:
            ms.append({"role": "assistant", "content": p["resposta"], **({"web": True} if p.get("pesquisou") else {})})
        m.falou(quem, dito, ms, bool(p.get("ensaio")))

    def _da_memoria(self, p, dito):
        """"o que eu pedi antes?", "quais luzes eu acendi?", "esquece o que eu falei": responde com o que ficou guardado, sem a IA inventar."""
        t, m = re.sub(regras.CHAMA, "", plano(" ".join(palavras(dito)))), self.agir.memoria
        if re.fullmatch(r"(?:esquec\w+|apag\w+|limp\w+) (?:tudo )?(?:o que (?:eu|a gente) (?:te )?(?:falei|disse|pedi|conversou|falou)|(?:a )?(?:sua |tua )?memoria|(?:a |essa |nossa )?conversa)(?: (?:antes|ate agora|hoje))?", t):
            if not p.get("ensaio"):
                m.esquece(); self.tropecos.apaga(); self.ditas.clear()
            return "Pronto, esqueci o que a gente conversou."
        x = re.fullmatch(r"(?:voce )?(?:lembra |sabe |me diz |me fala )?(?:de )?(?:quais|que|qual)(?: (?:foram|foi|sao|e))? (?:as |a )?(?:luz|luzes|lampadas?) (?:que )?(?:eu|voce|a gente) (?:mandei |pedi (?:para|pra) (?:voce )?)?(acend|lig|apag|deslig)\w*(?: (?:antes|anteriormente|agora ha pouco|hoje|por ultimo))?", t)
        if x:
            liga, ls = x[1] in ("acend", "lig"), self.agir.motor.lista()
            ids = {i for f, l in m.das_luzes()["feitas"] if l == liga for i in f}
            quais = [l for l in ls if L.quem(l) in ids]
            return f"{'Acendi' if liga else 'Apaguei'} {L.fala(quais, ls)}." if quais else f"Não lembro de ter {'acendido' if liga else 'apagado'} nenhuma luz de ontem para cá."
        fim = r"(?: (?:antes|anteriormente|agora ha pouco|agora|por ultimo|da ultima vez))*"
        if not re.fullmatch(r"(?:voce )?(?:ainda )?(?:(?:se )?lembra |sabe |me diz |me fala )?(?:d?o que|(?:qual|d?a) (?:foi |e )?(?:a )?ultima coisa que) (?:foi que )?(?:eu (?:te |lhe )?(?:pedi|falei|disse|mandei|perguntei)(?: (?:para|pra) voce| voce fazer| fazer)?|voce (?:fez|acabou de fazer|respondeu))" + fim + r"|qual (?:foi |e |era )?(?:(?:o )?(?:meu )?ultimo pedido|(?:a )?(?:minha )?(?:ultima pergunta|pergunta (?:anterior|de antes)))" + fim, t):
            return None
        f = [x for x in m.feitos if x[1] == _de_onde(p)][-1:]
        return f"Você disse: {f[0][2].strip().rstrip('.!?')}. E eu respondi: {f[0][3]}" if f else "Não lembro de nenhum pedido de ontem para cá."

    def _pendente(self, origem, ensaio):
        """A pergunta que ESTA origem deixou aberta, uma vez so. A feita em ensaio nunca vira acao de verdade."""
        q, ate, era_ensaio = self.pendentes.pop(origem, (None, 0, False))
        return q if q and time.monotonic() < ate and (ensaio or not era_ensaio) else None

    def _meus(self):
        return self.agir.motor.aparelhos() if hasattr(self.agir.motor, "aparelhos") else []

    def _pontos(self):
        return self.agir.motor.pontos() if hasattr(self.agir.motor, "pontos") else []

    def _entende(self, texto, ls, pendente=None):
        r = regras.entende(texto, ls, {**self.agir.memoria.das_luzes(), "meus": self._meus(), "pontos": self._pontos()})
        if pendente and "toca" in pendente and TOCA_ESSA.fullmatch(plano(" ".join(palavras(texto)))):
            return [pendente]
        if pendente and (r is None or len(palavras(texto)) <= 3):
            c = regras.completa(texto, pendente, ls)
            if c is not None:
                return c
        return r

    def _luzes_da_ia(self, pedidas, faltam, dito, ls, antes):
        """So vale lampada que existe e que a frase explica (nome, apelido, comodo, ou "tudo"). As repetidas contam uma vez."""
        geral = re.search(r"\b(tod[ao]s?|tudo|luzes|lampadas|casa|resto|outras?|demais)\b", dito)
        exceto = re.search(r"\b(menos|exceto|resto|outras?|demais|so|somente|apenas|tirando|fora)\b", dito)
        citadas = {L.quem(l) for l in ls if L.citada(l, dito)}
        if not citadas and not geral and antes:      # "apaga de novo": vale o assunto da fala anterior
            citadas = {L.quem(l) for l in ls if L.citada(l, plano(antes))}
        pode = lambda l: L.quem(l) in citadas or geral and (exceto or not citadas)
        sai, vai, sobra = [], {True: [], False: []}, None
        for nome, ligar in pedidas:
            exatas = [l for l in ls if plano(nome) in (plano(l["rotulo"]), plano(l["nome"]))]
            if len(exatas) == 1:
                achou = exatas
            else:
                x = regras.luz(nome, ligar, ls)[0]
                if "pergunta" in x and any(L.quem(l) in x["entre"] and pode(l) for l in ls):
                    sai.append(x)
                achou = [l for l in ls if L.quem(l) in x.get("luzes", [])]
            certas = [l for l in achou if pode(l)]
            vai[ligar] += [l for l in certas if l not in vai[ligar]]
            if not certas and not sai:
                sobra = ligar
        if re.search(r"\b(tod[ao]s?|tudo)\b", dito) and not exceto:      # "tudo na garagem": a lampada com o nome do comodo nao e a unica de la
            for ligar, v in vai.items():
                v += [l for l in ls if l not in v and L.quem(l) in citadas and any(l["area"] and l["area"] == x["area"] for x in v)]
        dois = [l for l in vai[True] if l in vai[False]]      # acender e apagar a mesma: nao sabe o que quer
        for ligar in (True, False):
            a = [l for l in vai[ligar] if l not in dois]
            if a:
                sai.insert(0, {"luzes": [L.quem(l) for l in a], "ligar": ligar, "nomes": [l["rotulo"] for l in a]})
        naos = [n for n in dict.fromkeys(chave(x) for x in faltam) if n and all(w in dito.split() for w in n.split()) and not L.acha(n, ls)[0]]
        if naos:
            sai.append({"diz": f"Não achei nenhuma luz com o nome {L.lista(naos)}."})
        elif not sai and sobra is not None and ls:
            sai.append(regras._qual("", sobra, ls))
        return sai

    def _do_modelo(self, texto, r, ls=None, antes=""):
        """Nada do modelo vale sem conferir: ferramenta da lista, argumentos validos e coerentes com o que foi dito."""
        ls = self.agir.motor.lista() if ls is None else ls
        passos, pedidas, dito = [], [], plano(" ".join(palavras(texto)))
        for nome, args in r["chamadas"][:MAXIMO * 8]:
            if nome == "virar_camera":      # so posicao que existe e que a frase cita; pedido de luz com o mesmo nome nao vira camera
                quais = [q for q in self._pontos() if isinstance(args, dict) and q["nome"] == args.get("posicao") and L.citada(q, dito)]
                if quais and not re.search(r"\b(acend|apag|luz|luzes|lampada|desl?ig)", dito):
                    passos += [x for x in regras.vai_camera(quais) if x not in passos]
                continue
            if nome in ("opcao_da_camera", "brilho_e_cor"):
                passos += [x for x in opcoes.da_ia(nome, args, dito, self._meus(), ls) if x not in passos]
                continue
            try:
                nome, args = valida(nome, args)
            except Invalida:
                continue
            if nome in SO_REGRA or nome == "ajustar" and args["o_que"] not in ajustes.PARA_MODELO:
                continue
            if nome == "ajustar" and "cronometro" in args["o_que"] and "cronometr" not in dito:
                continue
            if nome == "saida_de_som" and not re.search(r"\b(som|saida|audio|bluetooth|conect\w*|parei\w*|aparelho|caixas?|sound\w*|barra|ht\w*|fones?|tv)\b", dito):
                continue
            if nome == "luz" and re.search(r"\b(tod[ao]s?|tudo|luzes|lampadas)\b", plano(args["nome"])) and not re.search(r"\b(tod[ao]s?|tudo|luzes|lampadas|casa)\b", dito):
                continue      # o modelo quis mexer na casa toda sem ninguem pedir
            if nome == "luz":
                pedidas.append((args["nome"], args["ligar"]))
            elif {"faz": (nome, args)} not in passos and len(passos) < MAXIMO:
                passos.append({"faz": (nome, args)})
        passos = self._luzes_da_ia(pedidas, r.get("faltam") or [], dito, ls, antes) + passos
        if passos:
            return passos
        if not r["chamadas"] and not modelo.PEDIU.search(dito) and modelo.nega_casa(r.get("texto", "")):      # a conversa disse que a casa nao faz algo que ela faz
            quais = [l for l in ls if L.citada(l, dito)]
            liga = not re.search(r"\bdeix\w* .*\bescur|\bclar[ao]\b|\bacesas?\b", dito)      # "deixou o quarto no escuro" era "deixa"
            if len(quais) == 1:
                return [{"pergunta": f"Quer que eu {'acenda' if liga else 'apague'} {L.fala(quais, ls)}?", "sim": ("luz", {"nome": quais[0]["rotulo"], "ligar": liga})}]
            if quais:
                return [regras._qual("", liga, quais)]
            return [{"diz": "Isso eu consigo. Me diga o que fazer, por exemplo: acende a luz da sala."}] if re.search(r"\b(luz|luzes|lampada|escur\w*|clar[ao]|ilumin\w*)\b", dito) else [{"diz": NADA}]
        t = re.sub(r"[^\w\s.,!?;:%ºª°$+=/'\"()-]", "", r.get("texto", "")).strip()
        if not r["chamadas"] and modelo.repetiu(dito, t):
            return [{"diz": SEM_ESSA_LUZ if re.search(r"\b(luz|luzes|lampadas?)\b", dito) else NAO_SEI_FAZER}]
        return [{"diz": NADA if not t or r["chamadas"] or r.get("faltam") or modelo.mentiu(dito, t) else NAO_SEI_FAZER if re.search(r"\bferramentas?\b", t, re.I) and not re.search(r"\bferramentas?\b", dito) else t}]

    def _pergunta(self, p, x):
        self.pendentes = {k: v for k, v in self.pendentes.items() if v[1] > time.monotonic()}
        self.pendentes[_de_quem(p)] = x, time.monotonic() + VALE, bool(p.get("ensaio"))
        p["pergunta"] = True
        if "entre" in x and "luz" in x:      # os botoes da conversa. Passado o prazo da pergunta, vale a frase inteira
            p["opcoes"], p["ate"] = [[l["rotulo"], f"{'Acende' if x['luz'] else 'Apaga'} {l['rotulo']}"] for l in self.agir.motor.lista() if L.quem(l) in x["entre"]][:8], time.time() + VALE - 2
        return x["pergunta"]

    def _age(self, p, passos):
        ditos, fora = [], p.get("origem", "") not in DE_CASA
        for x in passos:
            if fora and not passo_de_fora(x):      # vale para o que veio da regra, do modelo ou de uma pergunta respondida
                ditos.append(SO_EM_CASA)
                continue
            if "diz" in x:
                ditos.append("O motor das lâmpadas não está respondendo." if x["diz"] == regras.SEM_LUZ and not self.agir.motor.vivo else x["diz"])
                continue
            if "hora" in x:
                ditos.append(time.strftime("São %H:%M."))
                continue
            if "luzes" in x:
                try:
                    f = self.agir.luzes(set(map(tuple, x["luzes"])), x["ligar"], p.get("ensaio", False))
                except OSError:
                    f = {"nome": "luz", "args": {"nome": ", ".join(x["nomes"]), "ligar": x["ligar"]}, "ok": False, "texto": "O motor das lâmpadas não respondeu."}
            elif "toca" in x:
                try:
                    f = {"nome": "tocar_musica", "args": {"busca": x["nome"]}, "ok": True, "texto": f"Tocaria {x['nome']}.", "ensaio": True} if p.get("ensaio") else self.agir.toca(x["toca"], x["nome"])
                except (OSError, ValueError):
                    f = {"nome": "tocar_musica", "args": {"busca": x["nome"]}, "ok": False, "texto": "O YT Music não respondeu."}
            elif "faz" in x:
                try:
                    f = self.agir.faz(*x["faz"], ensaio=p.get("ensaio", False))
                except Invalida:
                    ditos.append(NADA)
                    continue
            else:
                ditos.append(self._pergunta(p, x))
                continue
            if f.get("pergunta"):
                self._pergunta(p, f.pop("pergunta"))
            else:
                p["feito"].append(f)
            ditos.append(f["texto"])
        return ditos

    def _fim(self, p, resposta, erro=""):
        p["resposta"], p["erro"] = resposta, erro
        if p.get("voz", "nao") != "nao":
            try:
                rate, pcm, primeiro = self._etapa(p, "falar", self.voz, resposta)
                p["primeiro_som"] = round(primeiro * 1000)
                if p["voz"] == "toca" and self.toca_som:
                    self.toca_som(rate, pcm)
            except (OSError, ValueError) as e:
                p["erro"] = p["erro"] or "voz: " + type(e).__name__
        p["fase"] = "pronto"
        self.avisa(p)
