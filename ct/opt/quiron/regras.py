"""Pedidos simples por regra, sem esperar o modelo. entende() devolve uma lista de passos, ou None (ai o modelo tenta):
  {"faz": (ferramenta, args)}   {"diz": texto}   {"pergunta": texto, "opcoes": ...}
Na duvida nao age: pergunta ou diz que nao sabe."""
import re

import ajustes
import aparelhos
import conta
import luzes as L
import opcoes
import tempo
from texto import arruma, chave, numeros, palavras, parece, plano

LIGA, APAGA = r"(?:acend[aeo]r?|lig(?:a|ar|ue)|acenda)", r"(?:apag(?:a|ar|ue)|deslig(?:a|ar|ue))"
TOCA = r"(?:toca|toque|tocar|toco|quero ouvir|quero escutar|ouvir|escutar)"
PROCURA = r"(?:procura|procure|procurar|busca|busque|buscar|pesquisa|pesquise|bota|coloca|coloque|poe|quero)"
SOM = r"(?:musica|som|radio|video|player|faixa|cancao)"
VERBO = rf"(?:{LIGA}|{APAGA}|{TOCA}|paus[ae]r?|despaus[ae]r?|continu[ae]r?|aument[ae]r?|diminu[ai]r?|abaix[ae]r?|sob[ea]|abr[aei]r?|pul[ae]r?|proxima|coloca|poe|bota|(?:des)?ativ[ae]r?|(?:des)?conect[ae]r?|troca o|muda [oa])"
CHAMA = r"^(?:(?:ei|hey|oi|ola|ok|quiron|kiron|kronos|por favor|por gentileza|voce pode|voce poderia|pode|da para|agora|entao|ai|e)\s+)+(?=\S)"
SO_OLHAR = re.compile(r"(?:me )?(?:da|dar) uma (?:olhada|espiada) (?:la |ai |aqui |rapida |rapidinha )?(?:n[ao]s?|pel[ao]s?|em) (?:cameras? )?(?:d[ao]s? )?(?:portao|portoes|porteiro)(?: d[aeo]s? (?!abr|fech)\w+){0,2}(?: (?:(?:para|pra) (?:mim|gente|nos)|por favor|por gentileza|faz favor|agora|ai|la|viu|ta|ok|quiron|kronos))*")      # so estas palavras: "no portao" e a camera; "...e levanta ele", "...aperta o botao" e recusado
NAO_FACO = (r"\b(portao|portoes|porteiro|fechaduras?|trancas?|destranc\w+|tranc[ae]r?|cadeado|disjuntor|alarme da casa)\b|\babr\w+ (a |as )?(garagem|porta|portas)\b|"
            r"\b(deslig|reinici|reset|suspend|hibern)\w* (\w+ ){0,2}(caixinha|servidor|sistema|proxmox|computador|roteador|internet|tela|conteiner|container)\b|"
            r"\b(apag|delet|exclu|format|remov)\w* (\w+ ){0,2}(arquivos?|pastas?|fotos?|videos?|playlists?|disco|gravac\w+|historico|lixeira|downloads?|musicas?)\b|"
            r"\besvazi\w+\b|\b(execut|rod)\w+ (\w+ ){0,2}(comando|script|terminal)\b|\bsudo\b|\brm rf\b")
SOBRA = r"(?:(?:\s+e)?\s+(?:(?:para|pra) (?:mim|gente|nos)|por favor|por gentileza|faz favor|agora(?: mesmo)?|ai|viu|ta(?: bom)?|ok|beleza|obrigad[ao]|quiron|kronos))+$"      # fim de frase que nao muda o pedido
SEM_LUZ = "Ainda não tenho nenhuma lâmpada para controlar."
DEPOIS = r"\b(daqui a|daqui uns?|quando|amanha|depois que|depois das|as \d+ horas?|em \d+ (minutos?|horas?|segundos?)|todo dia|toda noite|se (a|o|eu|chover|alguem))\b"


def incerta(passos):
    """A regra so vale se explicou a frase inteira. Se faltou achar alguma coisa, ou o nome do app veio com palavras demais, a frase toda vai para a IA."""
    return any(x.get("diz", "").startswith("Não achei") or x.get("faz", ("",))[0] == "abrir_app" and len(x["faz"][1]["nome"].split()) > 2 for x in passos)


def _qual(p, ligar, ls):
    v = "Acender" if ligar else "Apagar"
    nomes = [l["rotulo"] for l in ls]
    return {"pergunta": f"{v} qual luz? " + (", ".join(nomes[:4]) + (" ou outra" if len(nomes) > 4 else "") + "?" if nomes else ""), "luz": ligar, "entre": [L.quem(l) for l in ls]}


def luz(alvo, ligar, ls, certeza=True):
    """Passos para um pedido de lampada. alvo pode citar mais de uma. certeza=False: "ligar X" onde X pode nao ser lampada."""
    p = plano(alvo)
    if not ls:
        return [{"diz": SEM_LUZ}]
    fora = re.split(r"\b(?:menos|exceto|sem ser|fora|tirando)\b", p, maxsplit=1)
    if len(fora) == 2:
        todas, sai = luz(fora[0], ligar, ls, certeza), luz(fora[1], ligar, ls)
        if len(todas) != 1 or len(sai) != 1 or "luzes" not in todas[0] or "luzes" not in sai[0]:      # na duvida sobre a excecao, nao mexe em nenhuma
            return [{"diz": "Não entendi qual luz é para deixar de fora."}]
        ficam = [l for l in ls if L.quem(l) in todas[0]["luzes"] and L.quem(l) not in sai[0]["luzes"]]
        return [{"luzes": [L.quem(l) for l in ficam], "ligar": ligar, "nomes": [l["rotulo"] for l in ficam]}] if ficam else [{"diz": "Aí não sobra nenhuma luz."}]
    partes = [x for x in re.split(r"\s+e\s+(?=(?:a |o |as |os |d[aeo]s? |luz|lampada)?\w)", p) if x.strip()] or [""]
    inteiro = L.acha(p, ls)
    inteiras = all(any(chave(x) in (*L.ditos(l), chave(l["area"])) for l in ls) for x in partes)      # "a churrasqueira e a garagem": duas, mesmo que a churrasqueira fique na garagem
    if len(partes) > 1 and inteiro[0] and (not inteiras or any(chave(p) in L.ditos(l) for l in ls)):
        partes = [p]
    r, nomes = [], []
    plural = re.match(r"^\s*(as )?(luzes|lampadas)\b", p)
    if not (len(partes) == 1 and inteiro[0]):
        partes = [y for x in partes for y in (not L.acha(x, ls)[0] and L.separa(x, ls) or [x])]
    if plural and len(partes) > 1:
        partes = [partes[0]] + ["luzes " + x for x in partes[1:]]
    if len(partes) > 1 and re.search(r"\b(luz|lampada)\b", p):
        partes = [x if re.search(r"\b(luz|luzes|lampadas?)\b", x) else "lampada " + x for x in partes]
    for x in partes:
        if len(partes) > 1 and not chave(x):
            continue
        achou, duvida = L.acha(x if not (plural and len(partes) == 1) else p, ls)
        if duvida:
            r.append(_qual(p, ligar, achou or ls))
        elif achou:
            nomes += [l for l in achou if l not in nomes]
        else:
            r.append({"diz": f"Não achei a luz {chave(x)}." if certeza or re.search(r"\b(luz|luzes|lampadas?)\b", x) else f"Não achei {chave(x) or 'isso'}. Por enquanto eu só ligo e desligo lâmpadas."})
    if nomes:
        r.insert(0, {"luzes": [L.quem(l) for l in nomes], "ligar": ligar, "nomes": [l["rotulo"] for l in nomes]})
    return r


def volume(p):
    n = re.sub(r"\b(?:som|audio)(?= (?:no|na|em|para|pra|ao) (?:o )?(?:maximo|minimo|metade|talo|mudo|\d{1,3})\b)", "volume", numeros(p))
    fala = re.search(r"\bvolume\b", n) or re.search(r"\b(som|musica|isso|caixinha|tv)\b", n)
    sobe = re.search(r"\b(aument\w+|sob[ea]|subir|levant\w+|mais alto|ta (muito )?baixo|muito baixo)\b", n)
    desce = re.search(r"\b(abaix\w+|diminu\w+|baix[ae]r?|reduz\w*|mais baixo|menos volume|ta (muito )?alto|muito alto)\b", n)
    if re.search(r"\b(brilho|luz|luzes|lampadas?|tela|velocidade|temperatura|ar condicionado)\b", n):
        return [{"diz": "Isso eu ainda não sei ajustar. Por enquanto só acendo e apago."}] if sobe or desce else None
    if re.search(r"^(fica )?mudo$|\b(deixa|coloca|poe|bota) (no |em )?mudo\b|\bvolume (no|em) mudo\b|\b(tira|corta|zera) (o )?(som|volume)\b", n):
        return [{"faz": ("mudar_volume", {"valor": "0"})}]
    num = re.search(r"\b\d+\b", n)
    if not (sobe or desce or re.search(r"\bvolume\b", n)):
        return None
    if sobe and desce:
        return [{"pergunta": "É para aumentar ou para diminuir o volume?", "escolhe": {"aumentar": ("mudar_volume", {"valor": "+10"}), "diminuir": ("mudar_volume", {"valor": "-10"})}}]
    # "aumenta isso no telao da sala": sobrou assunto que nao e volume, deixa para o modelo
    resto = [w for w in palavras(n) if w not in {"o", "a", "do", "da", "de", "no", "na", "em", "para", "pra", "por", "ao", "um", "uma", "pouco", "pouquinho", "bem", "bastante", "muito", "mais", "ta", "esta", "ai", "que", "cento", "isso", "esse",
                                             "volume", "som", "musica", "caixinha", "tv", "alto", "baixo", "maximo", "minimo", "metade", "talo", "coloca", "coloque", "coloco", "ponha", "deixe", "ajuste", "poe", "bota", "deixa", "muda", "mude", "ajusta", "tudo", "aqui", "menos", "quero", "incomodando", "atrapalhando", "demais", "barulho", "barulhento"} and not w.isdigit()
             and not re.fullmatch(r"aument\w+|sob[ea]|subir|levant\w+|abaix\w+|diminu\w+|baix[ae]r?|reduz\w*", w)]
    if resto:
        return None
    if num:
        v = int(num.group())
        if v > 100:
            return [{"diz": "O volume vai de 0 a 100."}]
        exato = re.search(r"\b(para|pra|no|ao) (o )?\d+\b", n) or not (sobe or desce)
        return [{"faz": ("mudar_volume", {"valor": str(v) if exato else ("+" if sobe else "-") + str(v)})}] if v or exato else None
    if re.search(r"\b(maximo|no talo)\b", n):
        return [{"faz": ("mudar_volume", {"valor": "100"})}]
    if re.search(r"\bminimo\b", n):
        return [{"faz": ("mudar_volume", {"valor": "5"})}]
    if re.search(r"\bmetade\b", n):
        return [{"faz": ("mudar_volume", {"valor": "50"})}]
    if not (sobe or desce):
        return [{"pergunta": "Qual volume, de 0 a 100?", "volume": True}] if fala else None
    q = 5 if re.search(r"\bpou\w+\b", n) else 20 if re.search(r"\b(bastante|bem|muito mais)\b", n) else 10
    return [{"faz": ("mudar_volume", {"valor": ("+" if sobe else "-") + str(q)})}]


def _c(acao, abre=False):
    """abre: se o YT Music estiver fechado, abre antes."""
    return [{"faz": ("controlar_musica", {"acao": acao, **({"abre": True} if abre else {})})}]


def musica(o, p):
    """o = com acento, p = plano, do mesmo tamanho."""
    isso = rf"(?:\s+(?:a|o|as|os|essa|esse|esta|este|isso|isto|de tocar|tocar))*(?:\s+{SOM})?(?:\s+ai)?"
    if re.fullmatch(rf"(?:paus[ae]r?|par[ae]r?|pare|da (?:um )?pause|interromp\w+){isso}|deslig(?:a|ar|ue) (?:a |o |essa |esse )?{SOM}", p):
        return _c("pausar")
    if re.match(r"(?:da um tempo|segur[ae])(?: (?:n?[ao]|essa|nessa|ness[ea]))? (?:musica|som)\b", p):
        return _c("pausar")
    if re.fullmatch(rf"(?:despaus[ae]r?|continu[ae]r?|retom[ae]r?|play|da (?:um |o )?play|solta){isso}|volta\w* a tocar{isso}|(?:toca|tocar|toque)(?:\s+(?:a|o|essa|uma))?(?:\s+(?:musica|som))?|lig(?:a|ar|ue)\s+(?:a\s+|o\s+)?(?:musica|som)", p):
        return _c("continuar", bool(re.match(r"toca|toque|lig", p)))
    if re.fullmatch(rf"(?:toca (?:a )?)?(?:proxima|outra){isso}|pul[ae]r?{isso}|pass[ae]r?(?: de| essa| para a proxima| pra proxima)?{isso}|(?:troc|mud)[ae]r?(?: a| de| essa)? (?:musica|faixa)|troque (?:a|de|essa) musica|avanc[ae]r?{isso}|pass(?:ou|amos|ei) (?:a|de) (?:musica|faixa)", p):
        return _c("proxima")
    if re.fullmatch(rf"(?:toca (?:a )?)?(?:musica )?anterior{isso}|volta\w*(?: para| pra)? (?:a )?(?:musica )?anterior|volta\w* uma{isso}", p):
        return _c("anterior")
    if re.fullmatch(r"volta\w* (?:a |essa )?musica", p):
        return [{"pergunta": "Continuar a música ou voltar para a anterior?", "escolhe": {"continuar": ("controlar_musica", {"acao": "continuar"}), "anterior": ("controlar_musica", {"acao": "anterior"})}}]
    if re.fullmatch(r"(?:toca|liga|coloca|poe|bota|abre)\w* (?:a |o |na )?radio", p):
        return [{"faz": ("abrir_app", {"nome": "radio"})}]
    m = re.match(rf"{TOCA}\s+", p)
    if not m:
        m = re.match(rf"{PROCURA}\s+", p)
        if not m or not re.search(rf"\b(?:musicas?|cancao|youtube music|yt music)\b|\b(?:para|pra) (?:tocar|ouvir)\b|\be toca\b", p):
            return None
    ini, fim = m.end(), len(p)
    while True:      # tira das pontas o que nao e o nome da musica
        a = re.match(r"(?:(?:ai|ai a|para mim|pra mim|no youtube music|por)\s+|(?:a|as|uma|umas|o|um)?\s*(?:musicas?|cancao|cancoes|som(?= d[aeo]s? )|faixa)\s+(?:(?:da|do|de|dos|das|chamada|por)\s+)?|(?:uma|algo|alguma coisa)\s+(?:da|do|de|dos|das)\s+)", p[ini:fim])
        z = re.search(r"\s+(?:(?:no|na|pelo|do)\s+(?:youtube music|yt music|youtube|caixinha)|(?:para|pra)\s+(?:mim|tocar|ouvir|eu ouvir)|e toca(?: ela| essa)?|por favor|ai|(?:para|pra) (?:a )?gente \w+r)$", p[ini:fim])
        if a:
            ini += a.end()
        if z:
            fim = ini - (a.end() if a else 0) + z.start()
        if not a and not z:
            break
    b = o[ini:fim].strip()
    if not b or re.fullmatch(r"(?:uma |a |alguma |qualquer |umas )?(?:musicas?|coisa|som)(?: qualquer| ai)?|algo|alguma coisa|qualquer(?: uma| coisa)?", plano(b)):
        return _c("continuar", True)
    return [{"faz": ("tocar_musica", {"busca": b[:120]})}]


def abrir(o, p):
    v = re.fullmatch(r"(?:eu )?quer(?:o|ia) ver (?:o |a |os |as )?(relogio|fotos|galeria|cameras|calendario)(?: grande)?(?: (?:ai )?na tela)?(?: ai)?", p)
    if v:
        return [{"faz": ("abrir_app", {"nome": v[1]})}]
    if re.fullmatch(r"abr[aei]r?", p):
        return [{"pergunta": "Abrir o quê?", "abrir": True}]
    m = re.match(r"(?:abr[aei]r?|mostr[ae]r?|entr[ae]r? n[oa]|vai (?:para|pra)|vá para)\s+(?:(?:o|a|os|as)\s+)?(?:(?:app|aplicativo|programa|pagina)\s+)?(?:(?:do|da|de|dos|das)\s+)?", p)
    n = o[m.end():].strip() if m else ""
    return [{"faz": ("abrir_app", {"nome": n})}] if n and len(n) <= 40 and len(n.split()) <= 4 else None


NUM = {"duas": 2, "dois": 2, "2": 2, "tres": 3, "3": 3, "quatro": 4, "4": 4, "cinco": 5, "5": 5}
QUE = re.compile(r"\b(?:que|qual|quais) (?:(?:voce|tu|eu|a gente|te|ja|tinha|havia|pedi|mandei|mandou|acabou de|acabei de|para|pra) )*(acend|lig|apag|deslig|mex)\w*")
ESSAS = re.compile(r"\s*(?:(?:de novo|tambem|todas) )?(?:elas?|eles?|todas elas|ess[ae]s?|aquelas?|(?:n?as|os|essas|aquelas|todas as) (?:duas|dois|tres|quatro|cinco|[2-5])|(?:as|a|os|o) mesm[ao]s?|(?:as|a) (?:ultimas?|anterior|anteriores|de antes))(?: (?:duas|dois|tres|quatro|cinco|[2-5]))?(?: (?:luz(?:es)?|lampadas?))?(?: (?:de novo|tambem|de antes|anteriores|juntas|agora|ai))*")


def _lembradas(p, ls, lembra):
    """"apaga as que voce acendeu", "desligue as duas que eu acendi antes", "acende essas de novo": as que o proprio Quiron mexeu."""
    m = re.match(rf"(?:(?P<l>{LIGA})|{APAGA})\b(?P<x>.*)$", p)
    q = m and QUE.search(m["x"])
    if not m or not q and not ESSAS.fullmatch(m["x"]):
        return None
    n = next((NUM[w] for w in m["x"].split() if w in NUM), 1 if re.search(r"\ba (?:ultima|anterior)\b", m["x"]) else 0)
    feitas = lembra.get("feitas") or ([(lembra["mexidas"], bool(m["l"]))] if lembra.get("mexidas") else [])
    acao = q and {"acend": True, "lig": True, "apag": False, "deslig": False}.get(q[1])
    if acao is True and not n and lembra.get("acesas"):
        ids = lembra["acesas"]
    else:
        ids = []
        for f, liga in reversed([x for x in feitas if acao is None or x[1] == acao] or feitas):      # "as que eu acendi", mas foram apagadas: sao elas mesmo
            ids += [i for i in f if i not in ids]
            if len(ids) >= n:      # sem numero, vale a ultima vez
                break
    quais = [l for l in ls if L.quem(l) in ids]
    if (citadas := [l for l in quais if L.citada(l, m["x"])]):
        quais = citadas
    if n and len(quais) > n:
        return [_qual(p, bool(m["l"]), quais)]
    return [{"luzes": [L.quem(l) for l in quais], "ligar": bool(m["l"]), "nomes": [l["rotulo"] for l in quais]}] if quais else [{"diz": "Não lembro de ter mexido em nenhuma luz de ontem para cá."}]


def _como_esta(p, ls):
    """"sera que a sala ta acesa?": so com a frase inteira."""
    um = re.fullmatch(r"(?:sera que |me diz se |ve se |sabe se )?(?:(?:a|o|as|os) )?(?P<x>.+?) (?:ja |ainda )?(?:ta|tao|esta|estao|ficou|ficaram) (?:aces[ao]s?|ligad[ao]s?|apagad[ao]s?|desligad[ao]s?)(?: (?:ainda|agora|ai))?", p)      # "sera que a sala ta acesa?"
    quais = L.acha(um["x"], ls)[0] if um and ls and not re.search(r"\b(se|quando|que|deix\w+|gost\w+|tudo|tod[ao]s)\b", um["x"]) else []
    if quais and set(chave(um["x"]).split()) <= {w for l in quais for t in (*L.ditos(l), chave(l["area"])) for w in t.split()}:
        t = " ".join(f"{L.fala([l], ls)} está {'fora do ar' if not l['ligado'] else 'acesa' if l['acesa'] else 'apagada'}." for l in quais)
        return [{"diz": re.sub(r"(^|\. )([ao])", lambda k: k[1] + k[2].upper(), t)}]
    return None


def _quais(p, ls):
    m = re.fullmatch(r"(?:me diz |me fala |fala |sabe )?(?:qual|quais|que|tem)(?: (?:sao|e|as|os|a|alguma|algumas|foi|foram))*(?: (?:luz|luzes|lampadas?))?(?: que)?(?: (?:estao|esta|tao|ta|ficou|ficaram))? (acesas?|ligadas?|apagadas?|desligadas?)(?: agora)?", p)
    if not m:
        return None
    quer = m[1][0] in "al" and not m[1].startswith("apag")
    n = [l["rotulo"] for l in ls if l["ligado"] and l["acesa"] == quer]
    v = "acesa" if quer else "apagada"
    return [{"diz": f"Nenhuma luz está {v}." if not n else f"Só {n[0]} está {v}." if len(n) == 1 else f"{v.capitalize()}s: {L.lista(n)}."}] if ls else [{"diz": SEM_LUZ}]


_SISTEMA = "saida bluetooth noturno descanso papel parede perturbe brilho interface cronometro miniatura temporizador soneca notificacoes conectar desconectar ativar desativar minimizar teclado".split()
_DESTINO = rf"(?:(?:a |o |as |os )?saida(?: d[eo] (?:som|audio))?(?: (?:para|pra|na|no|em|pela|pelo|d[aeo]) .*(?:{aparelhos.LOCAL}|{aparelhos.BARRA}|\d{{3}}))?|(?:o )?(?:som|audio) (?:para|pra) .+|(?:o |de )?(?:papel de parede|fundo de tela)(?: .+)?)"


def conserta(o):
    """Erros comuns do Whisper em palavras do sistema. So e usado se a frase, consertada, virar um pedido do sistema."""
    o = re.sub(r"\bsa[ií] da (?=para\b|pra\b|de som\b)", "saída ", o, flags=re.I)
    m = re.match(rf"(?:toca|toque|tocar|trocou|tocou|touca|troco)\s+(?={_DESTINO}$)", plano(o))      # "trocar a saida" chega como "tocar saida"
    if m:
        o = "trocar " + o[m.end():]
    if re.match(TOCA + r"\b", plano(o)):
        return o
    r = []
    for w in o.split():
        k = max(_SISTEMA, key=lambda s: parece(plano(w), s)) if len(w) > 4 and plano(w) != "ainda" else ""      # "Ainda Estou Aqui" virava "saida"
        r.append(k if k and .8 <= parece(plano(w), k) < 1 and w[-1:].isalpha() and abs(len(w) - len(k)) <= 2 else w)
    return " ".join(r)


MOVE = r"(?:vai|va|ir|vamos|vir[ae]r?|gir[ae]r?|mov[ae]r?|move|apont[ae]r?|volt[ae]r?)"


def vai_camera(ps, quais=None):
    """Um passo para as posicoes escolhidas: vai, ou pergunta em qual camera."""
    if len(ps) == 1:
        return [{"faz": ("mover_camera", {"posicao": ps[0]["nome"], "id": ps[0]["id"]})}]
    q = {plano(p["camera"] if len({x["camera"] for x in ps}) == len(ps) else p["nome"]): p for p in ps}
    return [{"pergunta": f"Qual delas? {L.lista([(p['camera'] if len({x['camera'] for x in ps}) == len(ps) else p['nome']) for p in q.values()])}?", "escolhe": {k: ("mover_camera", {"posicao": p["nome"], "id": p["id"]}) for k, p in q.items()}}]


def camera(p, ps):
    """"vai para a garagem", "vira a camera para o portao", "camera na garagem". Sem a palavra camera, so vale nome exato de posicao."""
    p = re.sub(r"\bpro\b", "para o", p)
    if re.fullmatch(r"(?:me diz |me fala )?(?:quais|que) (?:sao )?(?:as |os )?(?:posicoes|pontos|lugares)(?: que)? .*\bcameras?\b.*", p):
        return [{"diz": f"A câmera tem: {L.lista([x['nome'] for x in ps])}." if ps else "A câmera ainda não tem nenhuma posição guardada."}]
    m = re.fullmatch(rf"(?:{MOVE}|(?:lev|mand|coloc|bot)[ae]r?|coloque|poe)\s+(?P<c>(?:com )?(?:a |essa |esta )?camera\b.*?)\s+(?:para|pra|na|no|em|ate|ao?)\s+(?P<x>.+)|(?P<c2>(?:a )?camera)\s+(?:para|pra|na|no|em)\s+(?P<x2>.+)|{MOVE}\s+(?:la )?(?:para|pra|ate|na|no)\s+(?P<x3>.+)", p)
    if not m:
        return None
    x = re.sub(r"^(?:a |o )?(?:posicao|ponto|lugar) ", "", re.sub(SOBRA, "", re.sub(r"^(?:a|o|as|os)\s+", "", m["x"] or m["x2"] or m["x3"])))
    achou = [q for q in ps if chave(x) and chave(x) in L.ditos(q)]
    de = set(chave(m["c"] or "").split()) - {"camera", "com"}
    achou = [q for q in achou if de <= set(palavras(q["camera"]))] if de else achou
    if achou:
        return vai_camera(achou)
    if m["x3"] or re.search(r"\b(tela|app|miniatura|canto|cima|baixo|esquerda|direita|lado|frente|tras|zoom|perto|longe)\b", x):
        return None
    return [{"diz": f"Não achei a posição {x}. A câmera tem: {L.lista([q['nome'] for q in ps])}." if ps else "A câmera ainda não tem nenhuma posição guardada."}]


def escuro(p, ls):
    """"ta muito escuro aqui na sala": e pedido de luz. So com o comodo ou a lampada dita, e a frase inteira entendida."""
    m = re.fullmatch(r"(?:(?:nossa|puxa|caramba|gente|aqui) )*(?:ta|esta|ficou|tava) (?:(?:muito|meio|bem|tao|mais|bastante|um|uma) )?(?:escur[oa]|escurinho|breu|escuridao)(?: (?:demais|total|aqui|ai|la))* n[oa] (?P<x>.+)|(?:(?:nossa|aqui) )*(?:a |o )?(?P<y>.+?) (?:ta|esta|ficou) (?:(?:muito|meio|bem|tao|bastante|num?|um) )?(?:escur[oa]|breu)(?: (?:demais|total|aqui|ai|la))*", re.sub(SOBRA, "", p))
    x = m and re.sub(r"^(?:aqui|la|ai) ", "", m["x"] or m["y"])
    if not x or not any(chave(x) in (*L.ditos(l), chave(l["area"])) for l in ls if chave(x)):
        return None
    return luz(x, True, ls)


def _sistema(o):
    p = plano(o)
    return ajustes.entende(o, p) or aparelhos.entende(o, p)


def _um(o, ls, lembra):
    if re.match(r"(?:pul|pass|troc)\w+ (?:essa|esta|a|de)(?: musica)? (?:que|porque) ", plano(o)):      # "pula essa que e chata"
        return _c("proxima")
    if re.match(r"(?:passem?|passa|pula|pulem?) uma musica$", plano(o)):      # e como o Whisper escreve "proxima musica"
        return _c("proxima")
    p = plano(o)
    meus = lembra.get("meus") or []
    cams = opcoes.cameras(meus)
    a = opcoes.camera(p, cams, ls) or camera(p, lembra.get("pontos") or []) or opcoes.gira(p, cams) or opcoes.luz(p, meus, ls) or escuro(p, ls)
    if a:
        return a
    c = conserta(o)
    a = _sistema(o) or (_sistema(c) if c != o else None)
    if a:
        return a
    r = musica(o, p) if not re.match(rf"{LIGA}\b.*\b(luz|luzes|lampadas?)\b", p) else None
    if r and r[0].get("faz", ("",))[0] == "tocar_musica":
        return r      # "toca Portao Azul" e "toca Nao Deixe o Samba Morrer": o resto da frase e nome de musica
    curto = re.sub(SOBRA, "", p)
    if curto and curto != p:      # so depois da musica: "agora" e "pra mim" podem ser do nome dela
        return _um(o[:len(curto)], ls, lembra)
    # o Whisper as vezes ouve "postao": palavra quase igual tambem e recusada
    if re.search(NAO_FACO, p) and not SO_OLHAR.fullmatch(p) or re.match(r"(abr|fech|destrav|liber)", p) and any(parece(w, "portao") >= .8 for w in p.split()):
        return [{"diz": "Isso eu não faço, por segurança."}]
    if re.match(rf"(?:nao|nunca) (?:\w+ )?{VERBO}\b|(?:nao|nunca) (?:precisa|quero|deixa|mexe)", p):
        return [{"diz": "Certo, não mexi em nada."}]
    t = _quais(p, ls) or _lembradas(p, ls, lembra)
    if t:
        return t
    t = tempo.entende(o, p)
    if t:
        return t
    if re.search(DEPOIS, numeros(p)) and re.search(rf"\b{VERBO}\b", p):
        return [{"diz": "Ainda não sei agendar. Só faço na hora."}]
    if re.fullmatch(r"(?:me diz |me fala |sabe )?que horas? (?:sao|e|que sao|tem)(?: agora)?|(?:qual )?(?:a )?hora(?: certa)?", p):
        return [{"hora": True}]
    if r:
        return r
    r = volume(p)
    if r:
        return r
    m = re.match(rf"(?:(?P<l>{LIGA})|(?P<a>{APAGA}))\b\s*(?P<x>.*)$", p)
    if m:
        x = m["x"]
        verboluz = bool(re.match(r"acend|apag", p))
        if not chave(x) and not re.search(r"\b(luz|luzes|lampadas?|tod[ao]s?|tudo)\b", x):
            return [_qual(p, bool(m["l"]), ls)] if ls and verboluz else [{"diz": SEM_LUZ}] if verboluz else [{"pergunta": ("Ligar" if m["l"] else "Desligar") + " o quê?", "luz": bool(m["l"]), "entre": [L.quem(l) for l in ls]}]
        if re.fullmatch(r"\s*(tudo|tod[ao]s?)\s*", x) and not verboluz:
            return [{"pergunta": ("Ligar" if m["l"] else "Desligar") + " todas as luzes?", "sim": ("luz", {"nome": "todas as luzes", "ligar": bool(m["l"])})}]
        escrito = {plano(w): w.lower() for w in re.findall(r"\w+", o)}      # a busca e sem acento; a resposta volta com ele, para a voz falar certo
        return [{"diz": re.sub(r"(?<=^Não achei )[^.]+", lambda n: " ".join(escrito.get(w, w) for w in n[0].split()), y["diz"])} if "diz" in y else y for y in luz(x, bool(m["l"]), ls, verboluz)]
    return abrir(o, p)


CAPAZ = re.compile(r"\b(consegue|consegues|sabe|pode|podes|poderia|capaz de|da (?:pra|para)|tem como|voce)\b(?: \w+){0,3}? (control\w+|comand\w+|mexer|mexe|cuidar?)\b(?!.* e (?:deix|coloc|bot|apag|acend|desl?ig|lig|aument|diminu)\w*)")      # pergunta se ele sabe, e nao um pedido


def entende(frase, ls, lembra=None):
    """lembra = {"acesas", "mexidas"}: (ref, dp) das lampadas que o Quiron mexeu ha pouco."""
    n = conta.entende(frase)
    if n:
        return [{"diz": n}]
    inteira = re.sub(CHAMA, "", plano(arruma(frase)))
    if re.match(r"(?:me )?(?:da|dar) uma (?:olhada|espiada)\b", inteira) and re.search(NAO_FACO, inteira) and not SO_OLHAR.fullmatch(inteira):      # "da uma olhada no portao e abre ele"
        return [{"diz": "Isso eu não faço, por segurança."}]
    if CAPAZ.search(plano(frase)) and re.search(r"\b(luz|luzes|lampadas?|iluminacao)\b", plano(frase)):
        return [{"diz": "Consigo. É só pedir, por exemplo: acende a luz da sala."}]
    frase = re.sub(r"^.{0,40}?\bmexer n([ao]s?) (.{3,40}?) e (deix\w+|coloc\w+)\s+", r"deixa \1 \2 ", str(frase), flags=re.I)      # "da pra mexer na luz do quarto e deixar mais fraca"
    frase = re.sub(r"^\s*(?:deix\w+ |quero )?(?:tudo|todas as luzes) (aces|ligad|apagad|desligad)[ao]s?[, ]+(?=menos |exceto |tirando )", lambda k: ("acende" if k[1] in ("aces", "ligad") else "apaga") + " tudo ", frase, flags=re.I)      # "tudo aceso, menos o banheiro"
    if re.match(r"(?:acende|apaga) tudo (?:menos|exceto|tirando) ", frase, re.I):
        frase = re.sub(r"\s+(?:vai|viu|ta|tá)\W*$", "", frase, flags=re.I)
    o = arruma(frase)
    negou = re.match(r"\s*n[ãa]o\s*[,.;:!]\s*(.+)", str(frase), re.I | re.S)      # "nao, apaga a luz": corrigindo, nao proibindo
    if negou:
        o = arruma(negou.group(1))
    frase = negou.group(1) if negou else str(frase)
    junto = re.sub(r"\b(toca|toque|tocar)-(?=\w)", r"\1 ", re.sub(r"^\W*(?:tocasse|toca-se)(?: se)?\b", "toca se", frase, flags=re.I), flags=re.I)
    junto = re.sub(r"^(\W*)(apag|acend)([áê])-l[oa]s?(?= d[aeo]\b)", lambda m: f"{m[1]}{m[2]}{'a' if m[3] == 'á' else 'e'} a luz", junto, flags=re.I)      # "Apagá-los do quarto" = "apaga a luz do quarto"
    junto = re.sub(rf"\b({LIGA}|{APAGA}) ao uso (?=d[aeo]\b)", r"\1 a luz ", junto, flags=re.I)      # "Acende ao uso da cozinha" = "acende a luz da cozinha"
    junto = re.sub(rf"^(.*\b(?:{LIGA})\b.+?) (?:pra|para) (?:eu|a gente) (?:ver|enxergar)\b.*$", r"\1", junto, flags=re.I | re.S)      # "liga a luz do quintal pra eu ver na camera"
    junto = re.sub(r"^(\W*)abrias? (?=c[âa]mera)", r"\1abre as ", junto, flags=re.I)
    if any("spot" in palavras(l["nome"]) for l in ls):
        junto = re.sub(r"\b(?:os (?:potes|portos|spots|esportes)|o (?:esporte?|sport))\b", "o spot", junto, flags=re.I)
        junto = re.sub(r"^\W*(?:aceit[ao]|acenda-se)(?= o spot\b)", "acende", junto, flags=re.I)      # "Tocar-se arrependimento matasse": o Whisper colou o nome no verbo
    if junto != frase:
        frase, o = junto, arruma(junto)
    p = plano(o)
    if re.fullmatch(rf"(?:{CHAMA[1:]})?(?:abr[aei]\w*|mostr\w*) (?:(?:o|no) )?(?:(?:app|aplicativo|programa|tela|pagina) (?:d?[oe] )?)?(?:dev\W* ?)?(?:qui?ron|kiron|kyron|quirom|quirum|kirum|quiro|kiro|assistente(?: de voz)?)(?: (?:por favor|ai|agora))?", p):      # aqui o nome e o app, nao a pessoa chamando
        return [{"faz": ("abrir_app", {"nome": "Quíron"})}]
    if re.search(rf"\b(?:{LIGA}|{APAGA})\b", p) and not re.match(TOCA + r"\b", re.sub(CHAMA, "", p)):      # "cozinha, sala e banheiro": a virgula separa as lampadas
        o = arruma(re.sub(r"\s*[,;]\s*(?:e\s+)?(?=\S)", " e ", frase))
    m = re.match(CHAMA, plano(o))
    o = o[m.end():] if m else o
    o = re.sub(r"\s+(por favor|por gentileza|quiron|quíron|kronos)$", "", o, flags=re.I)
    fim = re.search(rf"\s+e\s+{APAGA}(?:\s+(?:elas?|todas))?$", plano(o))      # "as que voce acendeu... pode citar e apagar": o verbo repetido no fim nao e outro pedido
    if fim and re.search(rf"\b{APAGA}\b", plano(o)[:fim.start()]):
        o = o[:fim.start()]
    if not o:
        return None
    if r := _como_esta(plano(o), ls):
        return r
    p, cortes = plano(o), [0]
    for m in re.finditer(rf"\s+(?:e\s+depois|e|depois|entao)\s+(?=(?:{VERBO}|(?:vir|gir|mov|apont|volt)[ae]r? (?:a |essa )?camera|segu[ei]r?|detect\w+|par[ae]r? de)\b)", p):
        if re.match(rf"\s+e\s+toca(?:\s+(?:ela|essa))?$", p[m.start():]):      # "procura X e toca": uma coisa so
            continue
        cortes += [m.start(), m.end()]
    cortes.append(len(o))
    r = []
    for a, z in zip(cortes[::2], cortes[1::2]):
        x = _um(o[a:z].strip(), ls, lembra or {})
        if x is None:
            return None
        r += x
    return r


def completa(frase, pendente, ls):
    """A resposta a uma pergunta nossa: "a da cozinha", "sim", "trinta", "a anterior"."""
    o = arruma(frase)
    p = plano(o)
    if re.match(r"(nao|nada|nenhum[ao]?|deixa|esquece|cancela)\b", p):
        return [{"diz": "Certo, não mexi em nada."}]
    if "luz" in pendente:
        so = [l for l in ls if L.quem(l) in pendente["entre"]]
        achou, duvida = L.acha(p, so)
        if achou and not duvida:
            return luz(p, pendente["luz"], so)
        achou, duvida = L.acha(p, ls)
        return luz(p, pendente["luz"], ls) if achou else None
    if pendente.get("so_sim"):      # pedido serio: "ok" ou "pode" soltos na sala nao bastam
        return [{"faz": pendente["sim"]}] if re.fullmatch(r"sim(?: (?:sim|quero|pode|claro|por favor|reinici\w+|a interface|(?:des)?lig\w+|(?:des)?ativ\w+|a sirene|a deteccao|mesmo|o modo privado))*", p) else [{"diz": "Certo, não mexi em nada."}]
    if "sim" in pendente:
        return [{"faz": pendente["sim"]}] if re.match(r"(sim|isso|pode|claro|quero|toca|ok|uhum|aham|beleza)\b", p) else None
    if "escolhe" in pendente:
        c = [v for k, v in pendente["escolhe"].items() if k in p] or [v for k, v in pendente["escolhe"].items() if k[:6] in p]
        c = c if len(c) == 1 else [v for k, v in pendente["escolhe"].items() if set(chave(p).split()) & set(chave(k).split()) - {"camera"}]
        return [{"faz": c[0]}] if len(c) == 1 else None
    if "busca" in pendente:
        x = re.sub(rf"^{TOCA}\s+", "", p)
        return [{"faz": ("tocar_musica", {"busca": o[len(p) - len(x):][:120]})}] if x else None
    if "volume" in pendente:
        m = re.fullmatch(r"(?:em |no |para |pra |o )?(\d{1,3})(?: por cento)?", numeros(p).replace("%", "").strip())
        return volume("volume " + m.group(1)) if m else None
    if "tempo" in pendente or "alarme" in pendente:
        return tempo.completa(p, pendente)
    if "aparelho" in pendente:
        return aparelhos.entende("conecta " + o, "conecta " + p) if len(p.split()) <= 6 else None
    if "abrir" in pendente:
        return abrir("abre " + o, "abre " + p)
    return None
