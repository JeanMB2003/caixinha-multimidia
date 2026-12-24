"""As opcoes dos aparelhos do Tuya Local, falando: holofote, sirene, seguir movimento, visao noturna... da camera, girar, e brilho e cor das lampadas.
Quem sabe o que cada aparelho aceita e o motor (/opt/dispositivos): aqui so se entende o pedido. A camera dorme, e o motor so conta as opcoes dela
depois de falar com ela; por isso a frase e entendida pela lista daqui, e agir.py confere na camera na hora."""
import re

import luzes as L
from texto import chave, numeros, palavras, plano

CAM = r"d[ae]s? (?:minha )?cameras?"
QUEM = r"quem (?:passar|passa|entrar|aparecer|se mexer)(?: (?:n[ao]|pel[ao]|em) \w+)?"
OPS = {      # numero no motor: (como se fala, controle, jeitos de pedir)
    "134": ("a detecção de movimento", "liga", r"(?:(?:detec\w+|sensor|avis\w+|alertas?|percebe\w*) (?:de |o |os |por |quando (?:tiver |houver )?)?(?:movimentos?|presenca))"),
    "139": ("a detecção de som", "liga", r"(?:(?:detec\w+|sensor|avis\w+|alertas?|percebe\w*|escut\w+) (?:de |o |os |por |quando (?:tiver |houver )?)?(?:som|sons|barulhos?|ruidos?)|avis\w+ (?:se|quando) (?:\w+ )?(?:algum |um )?(?:som|barulho|ruido))"),
    "161": ("o modo de seguir movimento", "liga", rf"(?:(?:persegu|segu|acompanh|rastre)\w* (?:de |o |os |a |as |do )?(?:movimentos?(?: de {QUEM})?|pessoas?|gente|{QUEM})|rastreamento|rastreio|seguimento|auto ?tracking)"),
    "106": ("a sensibilidade do movimento", "escolhe", r"sensibilidade(?: (?:do|de|ao) movimentos?)?"),
    "138": ("o holofote", "liga", rf"(?:h?ol+of[oa]r?tes?|(?:refletor|luz|lampada|lanterna|farol|flash|led) {CAM})"),
    "159": ("a sirene", "liga", rf"(?:[sc]irene|sirena|(?:alarme|buzina) {CAM})"),
    "160": ("o volume da câmera", "nivel", rf"(?:(?:volume|som|audio|alto falante) {CAM})"),
    "105": ("o modo privado", "liga", r"(?:(?:modo )?(?:de )?(?:privado|privacidade))"),
    "124": ("a visão noturna", "escolhe", rf"(?:visao noturna|modo noturno {CAM}|infravermelho {CAM})"),
    "103": ("a imagem virada", "liga", r"(?:(?:des)?(?:vir|invert|gir)\w+ (?:a |de volta a )?imagem|imagem (?:invertida|virada|de (?:cabeca|ponta) (?:para|pra) (?:baixo|cabeca)))"),
    "104": ("a data na imagem", "liga", r"(?:(?:data|relogio|hora) (?:d?n?a) (?:imagem|cameras?))"),
    "188": ("a anticintilação", "escolhe", r"(?:(?:anti ?)?cintilac\w+)")}
QUAIS = {"124": (("auto", "automática", r"auto\w*"), ("ir_mode", "em infravermelho", r"infravermelho|preto e branco"), ("color_mode", "em cores", r"em cores|colorid[ao]|cor")),
         "106": (("0", "baixa", r"baix[ao]|minim[ao]|pouca"), ("1", "média", r"medi[ao]|normal"), ("2", "alta", r"alt[ao]|maxim[ao]|muita")),
         "188": (("0", "desligada", r"^\b$"), ("1", "em 50 hertz", r"50(?: ?(?:hz|hertz))?"), ("2", "em 60 hertz", r"60(?: ?(?:hz|hertz))?"))}
PERGUNTA_ANTES = {"159": "A sirene faz barulho alto. Ligo mesmo?", "105": "No modo privado a imagem da câmera some, nas gravações também. Ligo mesmo?"}
PERGUNTA_DESLIGA = {"134": "Sem a detecção de movimento a câmera para de vigiar. Desligo mesmo?", "139": "Sem a detecção de som a câmera para de avisar barulhos. Desligo mesmo?"}
DEPOIS_DE = {"159": " Para parar, diga: desliga a sirene.", "161": " Ela vai girar sozinha."}
NOMES = {"holofote": "138", "sirene": "159", "seguir movimento": "161", "detectar movimento": "134", "detectar som": "139", "sensibilidade do movimento": "106", "volume da câmera": "160",
         "visão noturna": "124", "modo privado": "105", "virar a imagem": "103", "data na imagem": "104", "anticintilação": "188"}
LADOS = {"cima": "1", "direita": "3", "baixo": "5", "esquerda": "7"}

OFF = r"\b(?:apag\w*|deslig\w*|desativ\w*|desabilit\w*|tir[ae]r?|cancel\w*|parou|pare|par[ae]r?(?: de)?|cal[ae]r?|silenci\w*|remov\w*|escond\w*|interromp\w*|encerr\w*|sai[ar]?(?: do)?)\b"
ON = r"\b(?:acend\w*|aces[ao]s?|lig[aou]\w*|ligue|ativ\w*|habilit\w*|toc[ae]r?|toque|dispar\w*|so[ae]r?|coloc\w+|poe|ponha|bot[ae]r?|us[ae]r?|comec\w*(?: a)?|volt[ae]r?(?: a)?|quero|deix\w*|mud[ae]r?|troc\w*|troque|mostr\w*|ajust\w*|faz|faca|fi(?:c|qu)\w*|entr[ae]r?(?: no)?)\b"
MAIS, MENOS = r"\b(?:aument\w*|sob[ea]r?|mais (?:alt[ao]|sensivel))\b", r"\b(?:diminu\w*|abaix\w*|reduz\w*|menos|mais baix[ao])\b"
SOBRA = r"\b(?:[aeo]|as|os|um|uma|d[aeo]|n[ao]|em|para|pra|por|cento|que|se|me|mim|ai|la|agora|favor|gentileza|pouco|pouquinho|bem|modo|funcao|opcao|nivel|mais|tambem|ja|fazer?|pode|voce|quiron|esta|essa|minha|hz|hertz|cameras?|qual|quanto|como|ver|sera|ele|ela)\b"
MOTIVO = re.compile(r" (?:que|porque|pra|para) (?:eu|ja|ta|esta|nao|tem|a gente)\b.*$")      # no fim da frase: "... pra eu ver filme"
VENDO = r"\b(?:ta|esta|estao|tao|ficou|qual|quanto|como)\b"


def cameras(meus):
    return [a for a in meus or [] if a.get("tipo") == "cam"]


def _nomes(cams):
    """As palavras dos nomes das cameras: "Camera Garagem" -> garagem."""
    return {w for a in cams for w in (*palavras(plano(a["nome"])), *palavras(plano(a.get("area") or "")))} - {"camera"}


def _passo(p, cams, dp, valor):
    """Um pedido ja entendido -> o passo. O que incomoda ou deixa a casa sem vigia (sirene, sumir a imagem, desligar a deteccao) pergunta antes, venha da regra ou da IA."""
    ws = set(p.split())
    ditas = [a for a in cams if ws & _nomes([a])] if len(cams) > 1 else cams
    if not cams:
        return {"diz": "Não vi nenhuma câmera no Tuya Local.", "so_casa": True}
    if len(ditas) != 1:
        return {"diz": f"Tem mais de uma câmera. Diga o nome dela junto: {L.lista([a['nome'] for a in cams])}.", "so_casa": True}
    f = ("opcao_camera", {"ref": ditas[0]["ref"], "dp": dp, "valor": valor})
    if valor is None:
        return {"pergunta": f"Como deixo {OPS[dp][0]}: " + ", ".join(n for _, n, _ in QUAIS[dp][:-1]) + f" ou {QUAIS[dp][-1][1]}?", "escolhe": {plano(n).split()[-1]: ("opcao_camera", {**f[1], "valor": v}) for v, n, _ in QUAIS[dp]}}
    q = PERGUNTA_ANTES.get(dp) if valor is True else PERGUNTA_DESLIGA.get(dp) if valor is False else None
    return {"pergunta": q, "sim": f, "so_sim": True} if q else {"faz": f}


def camera(p, cams, ls):
    """"liga o holofote", "para de seguir movimento", "volume da camera em 40", "a sirene ta ligada?". So vale com a frase inteira entendida; o resto vai para a IA."""
    if re.search(r"\b(musicas?|cancao|banda|album|minutos?|horas|segundos?|quando|amanha)\b", re.sub(r"\b(?:avis\w+|alert\w+) quando\b", "", p)):
        return None
    if re.fullmatch(r"(?:me (?:diz|fala) )?(?:o que|quais|que)(?: sao)?(?: as)?(?: (?:opcoes|funcoes|coisas|ajustes))? (?:da para |da pra |posso |voce (?:consegue |pode )?|eu posso )?(?:mudar|mexer|mexe|fazer|faz|controlar|controla|tem|ha|ajustar|muda)?(?: tem)? ?(?:n?d?a|com a|pela|pra|para a) (?:minha )?camera(?: tem)?(?: pela voz)?", p) and cams:
        return [{"faz": ("opcao_camera", {"ref": cams[0]["ref"], "dp": "", "valor": "lista"})}]
    p = MOTIVO.sub("", p)
    p = re.sub(r"\b(?:a )?(data|hora)s? e (?:a )?(?:data|hora)s?\b", r"\1", numeros(p).replace("%", " "))
    if "camera" not in p and any(re.search(r"\b(holofote|refletor)\b", " ".join(L.ditos(l))) for l in ls):      # ha uma lampada com esse nome
        return None
    r, quer = [], None
    for t in re.split(r"\s+e\s+(?:depois\s+)?|\s*,\s*", re.sub(r"\bpreto e branco\b", "infravermelho", p)):
        t, dps = re.sub(r"^\s*nao (\w+) mais\b", r"nao mais \1", t), []
        for dp, (_, _, rx) in OPS.items():
            m = re.search(rf"\b{rx}\b", t)
            if m:
                dps.append((dp, m[0])); t = t[:m.start()] + " " + t[m.end():]
        if len(dps) != 1:
            return None
        dp, dito = dps[0]; k = OPS[dp][1]
        nega = re.match(r"\s*nao\b", t) and re.search(r"\bmais\b", t)      # "nao detecta mais som"
        t = re.sub(r"^\s*nao\b", "", t) if nega else t
        off, on = re.search(OFF, t), re.search(ON, t)
        ve = re.search(VENDO, t) and not re.search(r"\b(deix\w*|coloc\w*)", t)
        num = re.search(r"\b\d{1,3}\b", t)
        mais, menos = re.search(MAIS, t), re.search(MENOS, t)
        v = next((o[0] for o in QUAIS.get(dp, ()) if re.search(rf"\b(?:{o[2]})\b", re.sub(rf"{MAIS}|{MENOS}", " ", t))), None)
        resto = t
        for rx in (OFF, ON, MAIS, MENOS, VENDO, *([rf"\b(?:{o[2]})\b" for o in QUAIS.get(dp, ())]), r"\b(?:\d{1,3}|maximo|minimo|metade)\b" if k == "nivel" else r"^\b$", SOBRA):
            resto = re.sub(rx, " ", resto)
        if set(resto.split()) - _nomes(cams):
            return None
        verbo = dp in ("134", "139", "161") and not re.match(r"(sensor|rastre\w*o|seguimento|deteccao|detector|alertas?)\b", dito) or dp == "103" and re.match(r"(des)?(vir|invert|gir)", dito)      # o proprio nome ja e o pedido: "segue o movimento"
        if ve:
            q = "ver"
        elif k == "liga":
            q = False if off or nega or dito.startswith("des") else True if on else "troca" if dp == "103" and verbo else True if verbo else quer if isinstance(quer, bool) else None
            if q is None:
                return None
        elif k == "nivel":
            teto = "100" if "maximo" in t else "1" if off or "minimo" in t else "50" if "metade" in t else ""
            q = teto or (("+" if mais else "-" if menos else "") if not re.search(r"\b(?:para|pra) \d", t) else "") + num[0] if num else teto or ("+20" if mais else "-20" if menos else "")
            if not q or int(q) > 100:
                return [{"diz": "O volume da câmera vai de 1 a 100. Diga, por exemplo, volume da câmera em 40.", "so_casa": True}]
        else:
            q = v or ("+1" if mais else "-1" if menos else None)
            if dp == "188" and q is None and (off or on):
                q = "0" if off else "2"      # no Brasil a rede e de 60 Hz
            if q is None and not (on or off):
                return None
            if q in ("+1", "-1") and dp != "106":
                q = None
        quer = q if isinstance(q, bool) else quer
        r.append(_passo(p, cams, dp, q))
    return r or None


def gira(p, cams):
    """"vira a camera um pouco para a esquerda". Depois das posicoes: uma delas pode se chamar Direita."""
    m = re.fullmatch(r"(?:vir|gir|mov|mex|apont|lev|sub|desc|sob|abaix|levant)[aeo]r?(?: (?P<c>(?:a |essa |esta )?camera(?: d[aeo] \w+| \w+)??))?(?P<q> (?:so |mais |bem )?(?:um |uma )?(?:pouco|pouquinho|tiquinho|bastante|muito|mais))?(?: (?:mais )?(?:para|pra|pro|a|ao))?(?: (?:a|o|lado))*(?: (?:direito|esquerdo))? ?(?P<l>cima|baixo|direita|esquerda|direito|esquerdo)?(?P<q2> (?:so |mais )?(?:um |uma )?(?:pouco|pouquinho|bastante|muito|mais))?(?: (?:a|da) camera)?", p)
    if not m or not cams or not (m["c"] or "camera" in p or re.match(r"(?:vir|gir)", p)):
        return None
    if set((m["c"] or "").split()) - {"a", "essa", "esta", "camera", "de", "da", "do"} - _nomes(cams) - set(LADOS) - {"mais", "um", "para", "pra", "so", "bem"}:      # outra camera, que nao e do Tuya: quem mexe nela e a tela
        return None
    l = m["l"] or next((x for x in ("direito", "esquerdo") if x in p), None) or ("cima" if re.match(r"(?:sub|sob|levant)", p) else "baixo" if re.match(r"(?:desc|abaix)", p) else None)
    if not l:
        return None
    l = {"direito": "direita", "esquerdo": "esquerda"}.get(l, l)
    q = (m["q"] or "") + (m["q2"] or "")
    x = _passo(p, cams, "", l)
    return [{"faz": ("girar_camera", {"ref": x["faz"][1]["ref"], "lado": l, "quanto": "muito" if re.search("bastante|muito", q) else "pouco" if "pouc" in q or "pouq" in q or "tiq" in q else "normal"})}] if "faz" in x else [x]


# -- lampadas que tem brilho e cor
CORES = {"vermelh": (0, "vermelha"), "laranja": (8, "laranja"), "amarel": (15, "amarela"), "verde": (33, "verde"), "ciano": (50, "ciano"), "azul": (67, "azul"), "rox": (76, "roxa"), "lilas": (78, "lilás"), "violeta": (76, "violeta"), "rosa": (91, "rosa")}
TONS = {"quente": (0, "quente"), "amarelad": (15, "amarelada"), "neutr": (50, "neutra"), "branc": (50, "branca"), "fri": (100, "fria")}
_COR = rf"\b({'|'.join(CORES)})(?:[ao]s?|inh[ao]s?)?\b"
_TOM = rf"\b({'|'.join(TONS)})(?:[ao]s?)?\b"
FORCA = r"\b(?:brilho|intensidade|claridade|forca)\b"
FALA_LUZ = re.compile(rf"{FORCA}|{_COR}|{_TOM}|\bcor\b|\b(?:frac|fort|fraqu)\w*|\bmais (?:clar|escur)\w*|\bmenos (?:clar|escur|fort)\w*|\bpor cento\b|%")
_MEXE = r"\b(?:deix\w*|coloc\w*|coloque|poe|ponha|bot[ae]r?|mud[ae]r?|troc\w*|troque|ajust\w*|quero|faz|acend\w*|lig(?:a|ar|ue)|aument\w*|diminu\w*|abaix\w*|sob[ea]r?|reduz\w*)\b"


def tem(meus, l, k):
    """O controle k (brilho, tom, cor) do mesmo aparelho desta lampada, ou None. Fora do ar, o motor nao sabe: None."""
    return next((f for a in meus if a["ref"] == l["ref"] and a.get("tipo") == "lam" for f in a.get("funcoes") or [] if f.get("k") == k), None)


def luz(p, meus, ls):
    """"deixa a luz do quarto azul", "brilho do quarto em 30", "a luz do quarto mais fraca"."""
    p = MOTIVO.sub("", p)
    n = numeros(p).replace("%", " ")
    if not FALA_LUZ.search(p) and not re.search(r"\b(?:em|para|pra) \d{1,3}$", n.strip()) or re.search(r"\b(minutos?|horas?|segundos?|volume|som|tela|caixinha|musicas?|camera|quando|amanha|modo|papel|fundo|tema)\b", n) or re.match(r"nao\b", p):
        return None
    if not (re.search(rf"^{_MEXE}|{FORCA}", n) or re.match(r"(?:a |as )?(?:luz|lampada)", n)):
        return None
    if re.search(r"\b(?:ta|esta|ficou) ", n) and (acha := re.search(r"\b(?:ta|esta|ficou) (?:muito |bem |meio |tao )?(frac|fort|clar|escur)\w*", n)) and re.search(r"\bluz|\blampada", n):      # "ta muito forte": quer menos
        n = n[:acha.start()] + (" mais forte" if acha[1] in ("frac", "escur") else " mais fraca") + re.sub(_MEXE, " ", n[acha.end():])
    cor, tom, num = re.search(_COR, n), re.search(_TOM, n), re.search(r"\b\d{1,3}\b", n)
    sobe = re.search(r"\b(?:aument|sob[ea]|mais (?:fort|clar|brilho)|menos escur)", n)
    desce = re.search(r"\b(?:diminu|abaix|reduz|mais (?:frac|fraqu|escur)|menos (?:fort|clar|brilho)|fraquinh)", n)
    if cor:
        o, v = "cor", str(CORES[cor[1]][0])
    elif tom:
        o, v = "tom", str(TONS[tom[1]][0])
    else:
        o = "brilho"
        v = "100" if re.search(r"\bmaximo\b|\bbem fort", n) else "5" if re.search(r"\bminimo\b|\bbem fra", n) else "50" if "metade" in n else (("+" if sobe else "-" if desce else "") if not re.search(r"\b(?:para|pra) \d", n) else "") + num[0] if num else "+25" if sobe else "-25" if desce else "20" if re.search(r"\bfrac", n) else "100" if re.search(r"\bfort", n) else ""
    resto = re.sub(rf"{_MEXE}|{FORCA}|{_COR}|{_TOM}|\bcor\b|\b(?:frac|fort|fraqu|clar|escur)\w*|\b(?:mais|menos|bem|um|uma|pouco|pouquinho|em|na|no|para|pra|por|cento|maximo|minimo|metade|luz|luzes|lampadas?|a|o|as|os|de|da|do|e|ta|esta|muito|demais|ai|agora|favor|mim|com|que|\d+)\b", " ", n)
    k, com = chave(resto), [l for l in ls if tem(meus, l, o)]
    if k:
        quais = [l for l in ls if k in (*L.ditos(l), chave(l["area"]))]
        if not quais and re.search(r"\b(?:luz|lampada|brilho)\b", n):
            quais = L.acha("luz " + resto, ls)[0]
            quais = quais if all(any(L.citada(l, w) for l in quais) for w in k.split()) else []
    else:
        quais = com if len(com) == 1 and re.search(r"\b(?:luz|lampada)\b", n) else []
    if not quais:
        return None
    return passo_luz(meus, ls, quais, o, v)


def passo_luz(meus, ls, quais, o, v):
    if o == "brilho" and (not v or abs(int(v)) > 100):
        return [{"diz": "O brilho da luz vai de 1 a 100. Diga, por exemplo, brilho do quarto em 40."}]
    bons = [l for l in quais if tem(meus, l, o)]
    if not bons:
        fora = [l for l in quais if not l["ligado"]]
        t = L.fala(fora or quais, ls); t = t[0].upper() + t[1:]
        um = len(fora or quais) == 1
        return [{"diz": t + ((" não está respondendo." if um else " não estão respondendo.") if fora else f" só {'acende e apaga' if um else 'acendem e apagam'}: {'não muda' if um else 'não mudam'} {'o brilho' if o == 'brilho' else 'de cor'}.")}]
    return [{"faz": ("opcao_luz", {"ref": l["ref"], "o_que": o, "valor": v})} for l in bons]


# -- para a IA: so entram na lista dela quando a frase fala disso
def _f(nome, sobre, props, obriga):
    return {"type": "function", "function": {"name": nome, "description": sobre, "parameters": {"type": "object", "properties": props, "required": obriga}}}


FALA_CAMERA = re.compile("|".join(rf"\b{rx}\b" for _, _, rx in OPS.values()) + r"|\b(?:holof\w*|sirene)\b")
DA_CAMERA = _f("opcao_da_camera", "Liga, desliga ou muda uma opção da câmera da casa", {"opcao": {"type": "string", "enum": list(NOMES)}, "valor": {"type": "string", "description": "ligar, desligar, um número, ou: automática, infravermelho, em cores, baixa, média, alta"}}, ["opcao", "valor"])
DA_LUZ = _f("brilho_e_cor", "Muda o brilho ou a cor de uma lâmpada", {"lampada": {"type": "string"}, "valor": {"type": "string", "description": "a cor (azul, vermelha, quente, fria), ou o brilho: 40, mais, menos"}}, ["lampada", "valor"])


def para_ia(fala, meus, ls):
    return ([DA_CAMERA] if cameras(meus) and FALA_CAMERA.search(fala) else []) + ([DA_LUZ] if FALA_LUZ.search(fala) and any(tem(meus, l, "brilho") for l in ls) else [])


def da_ia(nome, args, dito, meus, ls):
    """O que a IA pediu vira uma frase simples e passa pela mesma regra: nada dela escolhe numero de aparelho."""
    if not isinstance(args, dict):
        return []
    v = plano(str(args.get("valor") or ""))[:30]
    if nome == "opcao_da_camera":
        dp = NOMES.get(args.get("opcao"))
        cams = cameras(meus)
        if not dp or not v or not cams or not (re.search(OPS[dp][2], dito) or re.search(r"\bcamera\b", dito)):
            return []
        if OPS[dp][1] == "liga":
            q = False if re.search(OFF, v) or v in ("nao", "false") else True if re.search(ON, v) or v in ("sim", "true") else None
            return [_passo(dito, cams, dp, q)] if q is not None else []
        r = camera(f"coloca {plano(OPS[dp][0])} em {v}", cams[:1], [])      # so para ler o valor
        x = r and r[0].get("faz")
        return [_passo(dito, cams, dp, x[1]["valor"])] if x else r or []
    quais = [l for l in ls if L.citada(l, plano(str(args.get("lampada") or ""))) and L.citada(l, dito)]
    if not quais or re.search(r"\b(apag|deslig)", dito):
        return []
    return luz(f"deixa a luz {quais[0]['rotulo'].split(' (')[0].lower()} " + ({"mais": "mais forte", "menos": "mais fraca"}.get(v) or (f"em {v}" if v.isdigit() else v)), meus, ls) or []


def confere(nome, a):
    """Os argumentos de opcao_camera, girar_camera e opcao_luz, ou None."""
    if not re.fullmatch(r"[\w-]{1,40}", str(a.get("ref"))):
        return None
    v = a.get("valor")
    if nome == "girar_camera":
        return {"ref": a["ref"], "lado": a["lado"], "quanto": a["quanto"]} if a.get("lado") in LADOS and a.get("quanto") in ("pouco", "normal", "muito") else None
    if nome == "opcao_luz":
        return {"ref": a["ref"], "o_que": a["o_que"], "valor": v} if a.get("o_que") in ("brilho", "tom", "cor") and isinstance(v, str) and re.fullmatch(r"[+-]?\d{1,3}", v) and abs(int(v)) <= 100 else None
    dp = a.get("dp")
    if dp == "" and v == "lista":
        return {"ref": a["ref"], "dp": "", "valor": v}
    if dp not in OPS:
        return None
    k = OPS[dp][1]
    certo = v == "ver" or (isinstance(v, bool) or v == "troca" if k == "liga" else isinstance(v, str) and (re.fullmatch(r"[+-]?\d{1,3}", v) and abs(int(v)) <= 100 if k == "nivel" else v in ("+1", "-1") or v in [o[0] for o in QUAIS[dp]]))
    return {"ref": a["ref"], "dp": dp, "valor": v} if certo else None


# -- fazer
def _maiusc(t):
    return t[0].upper() + t[1:]


def _como(dp, v):
    f = OPS[dp][0][0] == "a"
    return ("ligad" if v else "desligad") + ("a" if f else "o") if isinstance(v, bool) else f"em {v}" if OPS[dp][1] == "nivel" else next((n for o, n, _ in QUAIS[dp] if o == v), str(v))


def faz_camera(motor, a, ensaio):
    """-> (deu certo, texto, extra)"""
    dp, v = a["dp"], a["valor"]
    nome = OPS[dp][0] if dp else ""
    if ensaio:
        return True, "Olharia as opções da câmera." if v in ("ver", "lista") else f"Mudaria {nome}: {_como(dp, v) if v != 'troca' and str(v)[0] not in '+-' else 'mudar' if v == 'troca' else v}.", {"ensaio": True}
    c, erro = motor.olha(a["ref"])
    if erro:
        return False, erro, {}
    if v == "lista":
        return True, "Na câmera dá para mudar: " + L.lista([OPS[o["dp"]][0] for o in c["camera"] if o["dp"] in OPS]) + "." + (" Ela também gira." if c.get("gira") else ""), {"nada": True}
    o = next((o for o in c["camera"] if o["dp"] == dp), None)
    if not o:
        return False, f"Essa câmera não tem {nome[2:]}.", {}
    era = o["v"]
    if v == "ver":
        return True, f"{_maiusc(nome)} está {_como(dp, era)}.", {"nada": True}
    if v == "troca":
        v = not era
    elif OPS[dp][1] == "nivel":
        v = max(1, min(100, era + int(v) if v[0] in "+-" else int(v)))
    elif v in ("+1", "-1"):
        v = str(max(0, min(2, int(era) + int(v))))
    if v == era:
        return True, f"{_maiusc(nome)} já estava {_como(dp, v)}.", {"nada": True}
    if not motor.muda(a["ref"], dp, v, lambda x: next((o["v"] == v for o in x.get("camera") or [] if o["dp"] == dp), False)):
        return False, f"Pedi, mas a câmera não confirmou: {nome[2:]}.", {}
    return True, (f"{'Liguei' if v else 'Desliguei'} {nome}." + (DEPOIS_DE.get(dp, "") if v else "") if isinstance(v, bool) else f"{_maiusc(nome)} agora está {_como(dp, v)}."), {}


def faz_gira(motor, a, ensaio):
    para = {"cima": "para cima", "baixo": "para baixo"}.get(a["lado"], "para a " + a["lado"])
    if ensaio:
        return True, f"Giraria a câmera {para}.", {"ensaio": True}
    c, erro = motor.olha(a["ref"])
    if erro or not c.get("gira"):
        return False, erro or "Essa câmera não gira.", {}
    motor.gira(a["ref"], LADOS[a["lado"]], {"pouco": .4, "normal": 1.2, "muito": 3.5}[a["quanto"]])
    return True, f"Girei a câmera {para}.", {}


def faz_luz(motor, a, ensaio):
    meus = motor.estado.get("meus") or []
    ls = motor.lista()
    l = next((l for l in ls if l["ref"] == a["ref"] and tem(meus, l, a["o_que"])), None)
    if not l:
        return False, "Essa luz não está respondendo.", {}
    f, k, v = tem(meus, l, a["o_que"]), a["o_que"], a["valor"]
    v = max(1, min(100, f["v"] + int(v))) if v[0] in "+-" else max(1, int(v)) if k == "brilho" else int(v)
    como = f"com brilho em {v}" if k == "brilho" else next((n for x, n in (CORES if k == "cor" else TONS).values() if x == v), "na cor pedida")
    t = _maiusc(L.fala([l], ls))
    if ensaio:
        return True, f"{t} ficaria {como}.", {"ensaio": True}
    if not l["ligado"]:
        return False, t + " não está respondendo.", {}
    certo = lambda x: next((abs(g["v"] - v) <= 2 for g in x.get("funcoes") or [] if g["dp"] == f["dp"]), False) and next((g["v"] for g in x.get("funcoes") or [] if g["dp"] == l["dp"]), False)
    if not motor.muda(a["ref"], f["dp"], v, certo):
        return False, t + " não confirmou.", {}
    return True, f"{t} está {como}.", {} if l["acesa"] else {"acendeu": L.quem(l)}
