"""O que a caixinha ja sabe fazer e da para pedir falando: modos, papel de parede, brilho, cameras, paginas, pesquisa...
FIXOS e VALORES sao a lista fechada: nome nosso -> acao da caixinha. Reiniciar, desligar, esvaziar lixeira, rede fora do ar e nomes ficam de fora de proposito."""
import re

from texto import numeros, palavras, plano

FIXOS = {      # nome: (acao, valor, resposta)
    "descanso_ligar": ("descanso", "", "Modo descanso ligado."), "descanso_sair": ("descanso", "sair", "Saí do descanso."), "apagar_tela": ("descanso", "escuro", "Tela apagada."),
    "noturno_ligar": ("noturno", "on", "Modo noturno ligado."), "noturno_desligar": ("noturno", "off", "Modo noturno desligado."),
    "nao_perturbe_ligar": ("nao_perturbe", "on", "Não perturbe ligado."), "nao_perturbe_desligar": ("nao_perturbe", "off", "Não perturbe desligado."),
    "papel_de_parede_aleatorio": ("papel_parede", "", "Papel de parede novo."),
    "papel_animado_ligar": ("papel_animado", "ligar", "Papel animado ligado."), "papel_animado_desligar": ("papel_animado", "desligar", "Papel animado desligado."),
    "papel_animado_calmo": ("papel_animado", "calmo", "Papel animado calmo."), "papel_animado_normal": ("papel_animado", "normal", "Papel animado normal."), "papel_animado_vivo": ("papel_animado", "vivo", "Papel animado mais vivo."),
    "modo_musica_abrir": ("modo_musica", "abrir", "Modo música ligado."), "modo_musica_sair": ("modo_musica", "sair", "Saí do modo música."),
    "modo_musica_disco": ("modo_musica", "disco", "Modo música, disco."), "modo_musica_montanhas": ("modo_musica", "montanhas", "Modo música, montanhas."),
    "modo_musica_barras": ("modo_musica", "barras", "Modo música, barras."), "modo_musica_liquido": ("modo_musica", "liquido", "Modo música, líquido."),
    "bluetooth_ligar": ("bluetooth", "on", "Bluetooth ligado."), "bluetooth_desligar": ("bluetooth", "off", "Bluetooth desligado."), "wifi_ligar": ("wifi", "on", "Wi-Fi ligado."),
    "inicio": ("inicio", "", "Tela inicial."), "central": ("central", "", "Central."), "gaveta": ("gaveta", "", "Gaveta de apps."), "avisos": ("avisos", "", "Aqui estão os avisos."),
    "minimizar": ("minimizar", "", "Minimizei."), "fechar": ("fechar", "", "Fechei."), "foto_da_tela": ("foto_tela", "", "Guardei a foto da tela."), "teclado": ("teclado", "", "Teclado."),
    "tela_deitada": ("tela_lado", "deitada", "Tela na horizontal."), "tela_em_pe": ("tela_lado", "retrato", "Tela na vertical."), "tela_cheia": ("cheia", "", "Tela cheia."),
    "cronometro_iniciar": ("cronometro", "inicia", "Cronômetro correndo."), "cronometro_pausar": ("cronometro", "pausa", "Cronômetro pausado."), "cronometro_zerar": ("cronometro", "zera", "Cronômetro zerado."),
    "adiar_alarme": ("adiar_alarme", "", "Adiei dez minutos."), "passeio_de_fotos": ("fotos", "passeio", "Passeando pelas fotos."), "fechar_miniatura": ("pip", "sair", "Fechei a miniatura."),
    "letra_branca": ("letra", "branca", "Letra branca."), "letra_preta": ("letra", "preta", "Letra preta."), "letra_automatica": ("letra", "auto", "Letra automática."),
    "app_em_cima": ("cima", "", "App na metade de cima."), "app_embaixo": ("baixo", "", "App na metade de baixo."), "app_em_janela": ("janela", "", "App em janela."), "trocar_de_app": ("troca", "", "Troquei de app."),
    "fixados": ("guardados", "abrir", "Aqui estão os fixados."), "bandeja": ("bandeja", "abrir", "Bandeja aberta."), "arrumar_paginas": ("paginas", "", "Pode arrumar as páginas."), "abertura": ("logo", "", "Mostrando a abertura."),
    "casa_flutuante": ("casa_solta", "deck", "Casa flutuando na tela."), "tirar_casa_flutuante": ("flutuante", "sair", "Tirei a casa flutuante."), "pesquisar_falando": ("pesquisar_falando", "", "Pode falar."), "buscar_musica": ("busca", "", "Busca de música."),
    "video_tocar": ("video_faz", "tocar", "Tocando o vídeo."), "video_pausar": ("video_faz", "pausar", "Vídeo pausado."), "video_avancar": ("video_faz", "+10", "Avancei dez segundos."), "video_voltar": ("video_faz", "-10", "Voltei dez segundos."),
    "info_da_foto": ("foto_info", "", "Informações da foto."), "mudo": ("mudo", "", "Som no mudo."), "tirar_do_mudo": ("mudo", "", "O som voltou."), "parar_gravacao": ("camera_grava", "", "Parei a gravação. O vídeo fica guardado."),
    "reiniciar_interface": ("reinicia_interface", "", "Reiniciando a interface."),
    "parar_de_ouvir": ("quiron_ouvir", "off", "Parei de ouvir. Para voltar, use o botão na tela.")}
_QUALQUER = lambda v: bool(palavras(v))
VALORES = {      # nome: (acao, o valor serve?, resposta)
    "papel_de_parede": ("papel_parede", _QUALQUER, "Papel de parede {}."), "brilho": ("brilho", lambda v: bool(re.fullmatch(r"[+-]?\d{1,3}", v)) and abs(int(v)) <= 100, "Brilho em {}."),
    "camera": ("camera", _QUALQUER, "Câmera {}."), "miniatura": ("pip", _QUALQUER, "Câmera {} em miniatura."), "foto_da_camera": ("camera_foto", _QUALQUER, "Foto da câmera {}."),
    "mexer_camera": ("camera_mexe", lambda v: v.split()[0] in ("cima", "baixo", "esquerda", "direita", "perto", "longe"), "Mexi a câmera."),
    "pesquisar": ("pesquisar", _QUALQUER, "Pesquisando {}."), "link": ("link", _QUALQUER, "Abrindo {}."), "arquivos": ("arquivos", lambda v: v in LUGARES.values(), "Abrindo {}."),
    "velocidade_da_musica": ("velocidade_musica", lambda v: v in ("0.5", "0.75", "1", "1.25", "1.5", "1.75", "2"), "Velocidade {}."), "pagina": ("pagina", lambda v: bool(re.fullmatch(r"proxima|anterior|\d", v)), "Página {}."),
    "tamanho_dos_avisos": ("avisos_tamanho", lambda v: v in ("pequeno", "medio", "grande"), "Tamanho dos avisos: {}."), "lugar_dos_avisos": ("avisos_lugar", lambda v: bool(re.fullmatch(r"(em cima|embaixo)( esquerda| direita| centro)?", v)), "Avisos {}."),
    "efeito_de_abrir": ("efeito_inicio", lambda v: v in ("cresce", "mergulho", "cartao", "onda"), "Efeito {}."), "efeito_da_barra": ("efeito_barra", lambda v: v in ("vira", "cresce", "pulo", "folha"), "Efeito {}."),
    "gravar_camera": ("camera_grava", _QUALQUER, "Gravando a câmera {}. Para terminar, diga: para a gravação."), "evento_da_camera": ("camera_evento", lambda v: v in ("ultimo", "anterior", "proximo"), "Evento da câmera: {}."),
    "hora_da_camera": ("camera_hora", lambda v: bool(re.fullmatch(r"([01]?\d|2[0-3]):[0-5]\d", v)), "Câmera às {}."), "tamanho_da_miniatura": ("pip_tamanho", lambda v: v in ("pequena", "media", "grande"), "Miniatura {}."),
    "pasta": ("pasta", _QUALQUER, "Pasta {}."), "tamanho_da_tela": ("tela_escala", lambda v: v.isdigit() and 70 <= int(v) <= 110, "Tamanho da tela em {}."), "tocar_arquivo": ("toca_arquivo", _QUALQUER, "Tocando {} das suas músicas."), "video": ("video", _QUALQUER, "Abrindo o vídeo {}."),
    "pagina_dos_ajustes": ("ajustes", lambda v: v in PAGINAS.values(), "Ajustes abertos."), "pagina_inicial": ("pagina_inicial", _QUALQUER, "Página {} como tela inicial."), "usar_como_pagina": ("usar_como_pagina", _QUALQUER, "{} como página."),
    "tirar_pagina": ("tirar_pagina", _QUALQUER, "Tirei a página {}."), "por_no_inicio": ("poe_no_inicio", _QUALQUER, "{} na tela inicial."), "segundo_app": ("segundo_app", lambda v: v in ("cartoes", "gaveta", "fileira"), "Segundo app por {}."), "fundo_do_efeito": ("efeito_fundo", lambda v: v in ("app", "tema"), "Fundo do efeito: {}."),
    "efeito_da_gaveta": ("efeito_gaveta", lambda v: v in ("vira", "cresce", "cortina", "abre"), "Efeito {}.")}
LUGARES = {"downloads": "downloads", "download": "downloads", "baixados": "downloads", "documentos": "documentos", "imagens": "imagens", "favoritos": "favoritos", "armazenamento": "armazenamento"}
PAGINAS = {"som": "som", "audio": "som", "tela": "tela", "brilho": "tela", "wifi": "rede", "wi fi": "rede", "wi-fi": "rede", "rede": "rede", "internet": "rede", "bluetooth": "bluetooth", "voz": "voz", "quiron": "voz", "assistente": "voz", "palavra": "palavra", "papel de parede": "papel", "estilo": "papel", "apps": "apps", "aplicativos": "apps",
           "sistema": "sistema", "descanso": "descanso", "noturno": "noturno", "avisos": "notif", "notificacoes": "notif", "seguranca": "seguranca", "senha": "seguranca", "teclado": "teclado", "atalhos": "teclado", "microfone": "mic", "hora": "hora", "data": "hora", "backup": "backup", "copia": "backup", "conexoes": "conexoes", "nao perturbe": "dnd", "janelas": "displays", "pessoas": "pessoas"}
IDS = {"yt music": "ytmusic", "youtube music": "ytmusic", "navegador": "chromium", "musica": "musicas", "telegram": "org.telegram.desktop", "whatsapp": "com.rtosta.zapzap", "zapzap": "com.rtosta.zapzap", "zap zap": "com.rtosta.zapzap", "loja": "org.gnome.software"}      # "por_no_inicio" quer o id
PERGUNTAS = {"avisos", "alarmes", "temporizador", "musica", "volume"}
ACOES = {a for a, *_ in [*FIXOS.values(), *VALORES.values()]} | {"avisos_diz", "trocafim"}
PARA_MODELO = [k for k in FIXOS if k not in ("parar_de_ouvir", "reiniciar_interface", "parar_gravacao", "abertura", "info_da_foto", "arrumar_paginas", "mudo", "tirar_do_mudo")]

ON = r"(?:ativ[ae]r?|reativ[ae]r?|lig(?:a|ar|ue)|coloc[ae]r?|coloque|poe|por|bota|entr[ae]r?|abr[aei]r?|inici[ae]r?|comec[ae]r?|comece|mud[ae]r?|vai|habilit[ae]r?|quero|deix[ae]r?|us[ae]r?|mostr[ae]r?|troc[ae]r?|troque)"
OFF = r"(?:desativ[ae]r?|deslig(?:a|ar|ue)|tir[ae]r?|tire|sa(?:i|ir|ia)|fech[ae]r?|desabilit[ae]r?|encerr[ae]r?|par[ae]r?|pare|cancel[ae]r?|apag(?:a|ar|ue))"
_LIG = r"(?:(?:o|a|os|as|no|na|em|do|da|de|para|pra|pro|ao|um|uma|meu|modo|caixinha|tela)\s+)*"
_PAPEL = r"(?:papel de parede|papel|plano de fundo|fundo de tela|wallpaper|wall paper)"


def _modo(p, nome):
    """"ativa o modo X" -> True, "sai do modo X" -> False, None = nao e isso. So o nome vale como ligar."""
    m = re.fullmatch(rf"(?:(?P<on>{ON})\s+|(?P<off>{OFF})\s+)?{_LIG}(?:{nome})(?: (?P<fim>ligado|ativado|desligado|desativado))?(?: (?:da|na) (?:caixinha|tela))?", p)
    return None if not m else not (m["off"] or (m["fim"] or "").startswith("des"))


def _f(k, v=""):
    return [{"faz": ("ajustar", {"o_que": k, "valor": v})}]


def _pergunta(p):
    """Perguntas sobre a propria caixinha."""
    for rx, k in ((r"(?:le|leia|ler|diz|me diz|fala|me fala|tem|tenho|chegou|quais|qual|que)\b.*\b(?:avisos?|notificac\w+|mensage\w+)\b.*", "avisos"), (r"(?:tem|tenho|quais?|que|a que horas?|que horas?)\b.*\b(?:alarmes?|despertador\w*)\b.*", "alarmes"),
                  (r"(?:quanto (?:tempo )?falta|falta quanto|quanto resta|como (?:esta|ta))\b.*(?:timer|temporizador|macarrao|forno|tempo|falta)?", "temporizador"), (r"(?:(?:que|qual)(?: e)?(?: o nome)?(?: d[ae])?(?: a| essa)?|quem (?:canta|esta cantando|ta cantando)(?: isso| essa)?|o que (?:esta|ta) tocando)(?: (?:musica|som))?(?: (?:e essa|e esta|esta tocando|ta tocando|tocando|toca agora))?", "musica"),
                  (r"(?:qual|quanto|em quanto)\b.*\bvolume\b.*", "volume")):
        if re.fullmatch(rx, p) and not (k == "musica" and not re.search(r"\b(musica|som|tocando|canta\w*)\b", p)) and not (k == "temporizador" and not re.search(r"falta|resta|timer|temporizador", p)):
            return [{"faz": ("perguntar", {"o_que": k})}]
    return None


def entende(o, p):
    """o = com acento, p = plano, do mesmo tamanho."""
    m = re.fullmatch(r"(?:toca|toque|tocar) (?:o arquivo (?P<x>.+)|(?P<y>.+) (?:das|nas) minhas musicas)", p)
    if m:
        k = "x" if m["x"] else "y"
        return _f("tocar_arquivo", o[m.start(k):m.end(k)])
    m = re.fullmatch(r"(?:toca|toque|tocar|abr[aei]r?) o video (?P<x>.+)", p)
    if m:
        return _f("video", o[m.start("x"):m.end("x")])
    if re.match(r"(?:toca|toque|tocar|ouvir|escutar)\b", p):
        return None
    q = _pergunta(p)
    if q:
        return q
    for nome, k in ((r"descanso|descansar|repouso|dormir|(?:protetor|protecao) de tela", ("descanso_ligar", "descanso_sair")), (r"(?:modo |tema )?noturno|modo (?:noite|escuro)|tema escuro", ("noturno_ligar", "noturno_desligar")),
                    (r"modo (?:claro|dia|diurno|colorido)|tema claro", ("noturno_desligar", "noturno_ligar")), (r"nao (?:me )?(?:perturb|pertub|incomod)\w+|modo (?:silencio|silencioso)", ("nao_perturbe_ligar", "nao_perturbe_desligar")),
                    (r"modo (?:de )?musica", ("modo_musica_abrir", "modo_musica_sair")), (r"blue ?tooth|blutuf|blutufe", ("bluetooth_ligar", "bluetooth_desligar")),
                    (r"(?:papel(?: de parede)?|fundo) (?:animado|vivo|em movimento)|animacao do (?:papel(?: de parede)?|fundo)", ("papel_animado_ligar", "papel_animado_desligar")),
                    (r"cronometro", ("cronometro_iniciar", "cronometro_pausar"))):
        v = _modo(p, nome)
        if v is not None and not (nome[0] == "b" and p in ("bluetooth", "abre o bluetooth", "abrir bluetooth")):      # "abre o bluetooth" e a pagina dos Ajustes
            return _f(k[not v])
    v = _modo(p, r"wi ?-?fi")
    if v is not None:
        return _f("wifi_ligar") if v else [{"diz": "O Wi-Fi eu não desligo por voz, para a caixinha não ficar sem rede."}]
    m = re.fullmatch(rf"(?:{ON}\s+)?{_LIG}modo (?:de )?musica\s+(?:(?:em|no|na|com|de|as|o|estilo)\s+)*(disco|montanhas?|barras?|liquido)", p)
    if m:
        return _f("modo_musica_" + {"montanha": "montanhas", "barra": "barras"}.get(m[1], m[1]))
    if re.fullmatch(r"(?:apag(?:a|ar|ue)|deslig(?:a|ar|ue)|escurec[ae]r?) (?:a |essa )?(?:tela|terra)", p):
        return _f("apagar_tela")
    if re.fullmatch(r"(?:acend[ae]r?|lig(?:a|ar|ue)|acord[ae]r?) (?:a |essa )?tela|acord[ae]r?", p):
        return _f("descanso_sair")
    if re.fullmatch(r"zer[ae]r? o cronometro|(?:reinici|reset)[ae]r? o cronometro", p):
        return _f("cronometro_zerar")
    # papel de parede
    m = re.fullmatch(rf"(?:(?:{ON}|escolh[ae]r?|sortei[ae]r?|alter[ae]r?)\s+)?(?:(?:o|a|um|outro|novo|meu|de|do)\s+)*{_PAPEL}(?P<x>.*)", p)
    if m:
        x = re.sub(r"^(?:(?:para|pra|por|pro|o|a|um|uma|no|na|em|com|de|modo|outro(?= \w)|mais|chamado|tela)\s+)+", "", m["x"].strip())
        if x in ("calmo", "normal", "vivo"):
            return _f("papel_animado_" + x)
        if not x or re.search(r"aleatori|qualquer|\boutr[oa]\b|diferente|\bnovo\b|sorte|surpres|random|\bmudar\b", x):
            return _f("papel_de_parede_aleatorio")
        return _f("papel_de_parede", x[:40]) if len(x.split()) <= 3 else None
    # brilho da tela: so se nao sobrar assunto (o de uma lampada ainda nao)
    n = numeros(p)
    if re.search(r"\bbrilho\b", n):
        resto = [w for w in palavras(n) if not re.fullmatch(r"brilho|tela|caixinha|[ao]|d[aeo]|n[ao]|em|para|pra|por|cento|um|pouco|pouquinho|bem|mais|menos|muito|maximo|minimo|metade|aument\w+|sob[ea]|abaix\w+|baix[ae]r?|diminu\w+|reduz\w*|coloc\w+|coloque|poe|bota|deix[ae]|mud[ae]|ajust[ae]|\d+", w)]
        if resto:
            return None
        d = re.search(r"\b\d{1,3}\b", n)
        sobe, desce = re.search(r"\b(aument|sob[ea]|mais)", n), re.search(r"\b(abaix|baix|diminu|reduz|menos)", n)
        v = "100" if "maximo" in n else "10" if "minimo" in n else "50" if "metade" in n else (("+" if sobe else "-") if (sobe or desce) and not re.search(r"\b(?:para|pra|em) \d", n) else "") + d[0] if d else "+15" if sobe else "-15" if desce else ""
        return _f("brilho", v) if v and abs(int(v)) <= 100 else [{"diz": "O brilho vai de 0 a 100. Diga, por exemplo, brilho em 60."}]
    # telas e janelas
    for rx, k in ((r"(?:(?:volt[ae]r?|vai|ir|abr[aei]r?|mostr[ae]r?) )?(?:(?:para|pra) )?(?:a |o )?(?:tela inicial|inicio|home)", "inicio"), (r"(?:abr[aei]r?|mostr[ae]r?) a central(?: de controle)?", "central"),
                  (r"(?:abr[aei]r?|mostr[ae]r?) (?:a gaveta(?: de apps)?|(?:todos )?os (?:apps|aplicativos)|a lista de (?:apps|aplicativos))", "gaveta"), (r"(?:(?:abr[aei]r?|mostr[ae]r?|quais|ver|le|ler)(?: sao)? )?(?:os |as |meus |minhas )?(?:avisos|notificacoes)", "avisos"),
                  (r"minimiz[ae]r?(?: (?:o |esse |este )?(?:app|aplicativo|janela|isso|tela))?", "minimizar"), (r"fech[ae]r?(?: (?:o |esse |este |a |essa )?(?:app|aplicativo|janela|isso|programa))?", "fechar"),
                  (r"(?:tir[ae]r?|faz|fazer|bat[ea]r?) (?:um |uma )?(?:print|captura|foto|printe)(?: da tela)|(?:tir[ae]r?|faz|fazer) (?:um )?printe?|captur[ae]r? a tela|print(?: da tela)?", "foto_da_tela"),
                  (r"(?:abr[aei]r?|mostr[ae]r?|escond[ea]r?|fech[ae]r?|tir[ae]r?) o teclado", "teclado"), (r"(?:coloc[ae]r?|bota|poe|deix[ae]r?) (?:(?:o app|isso) )?em tela cheia|tela cheia", "tela_cheia"),
                  (r"(?:vir[ae]r?|gir[ae]r?|coloc[ae]r?|deix[ae]r?|bota|poe) a tela (?:na |em |no )?(?:deitada|horizontal|modo paisagem|paisagem)", "tela_deitada"), (r"(?:vir[ae]r?|gir[ae]r?|coloc[ae]r?|deix[ae]r?|bota|poe) a tela (?:na |em |no )?(?:pe|vertical|modo retrato|retrato)", "tela_em_pe"),
                  (r"adi[ae]r?(?: o (?:alarme|despertador))?|soneca|mais (?:dez|10) minut\w+", "adiar_alarme"), (r"(?:(?:faz|mostr[ae]r?|comec[ae]r?|inici[ae]r?) )?(?:o |um )?(?:passeio (?:de|das|pelas) fotos|slide ?show)", "passeio_de_fotos"),
                  (r"(?:fech[ae]r?|tir[ae]r?) (?:a )?(?:miniatura|camera flutuante|camera pequena|pip)", "fechar_miniatura"), (r"(?:coloc[ae]r?|deix[ae]r?|mud[ae]r?|bota|poe)?\s*(?:a |as )?letras? (?:para |pra )?branca?s?", "letra_branca"),
                  (r"(?:coloc[ae]r?|deix[ae]r?|mud[ae]r?|bota|poe)?\s*(?:a |as )?letras? (?:para |pra )?pretas?", "letra_preta"), (r"(?:coloc[ae]r?|deix[ae]r?|mud[ae]r?|bota|poe)?\s*(?:a |as )?letras? (?:para |pra |no )?automaticas?", "letra_automatica")):
        if re.fullmatch(rx, p):
            return _f(k)
    COL = r"(?:coloc[ae]r?|coloque|bota|poe|deix[ae]r?|mand[ae]r?|jog[ae]r?|abr[aei]r?)"
    for rx, k in ((rf"{COL} (?:o app |isso |esse app |a janela )?(?:em cima|na metade de cima|na parte de cima)", "app_em_cima"), (rf"{COL} (?:o app |isso |esse app |a janela )?(?:embaixo|em baixo|na metade de baixo|na parte de baixo)", "app_embaixo"),
                  (rf"(?:{COL}|solt[ae]r?) (?:o app |isso |esse app )?(?:em|numa|na) janela|solt[ae]r? o app", "app_em_janela"), (r"(?:troc[ae]r?|troque|mud[ae]r?) (?:de |o )?(?:app|aplicativo)|(?:volt[ae]r? )?(?:para|pra) o (?:app|aplicativo) anterior|volt[ae]r? (?:para|pra) o (?:app|aplicativo) anterior", "trocar_de_app"),
                  (r"(?:abr[aei]r?|mostr[ae]r?) (?:os |o painel de |meus )?(?:fixados|guardados|capturas)", "fixados"), (r"(?:abr[aei]r?|mostr[ae]r?) a bandeja", "bandeja"), (r"(?:arrum|organiz)[ae]r? as paginas", "arrumar_paginas"), (r"(?:mostr[ae]r?|toc[ae]r?) a abertura", "abertura"),
                  (rf"(?:{COL}|solt[ae]r?|mostr[ae]r?) a casa (?:flutuante|flutuando|solta|na tela|por cima)", "casa_flutuante"), (r"(?:tir[ae]r?|fech[ae]r?) a casa(?: (?:flutuante|solta|da tela))", "tirar_casa_flutuante"), (r"(?:quero )?pesquis[ae]r? falando|pesquis[ae]r? por voz|abr[aei]r? a pesquisa", "pesquisar_falando"),
                  (r"abr[aei]r? a busca(?: de musicas?)?", "buscar_musica"), (r"(?:continu[ae]r?|despaus[ae]r?|play n)o? ?o video", "video_tocar"), (r"(?:paus[ae]r?|par[ae]r?) o video", "video_pausar"), (r"(?:avanc[ae]r?|adiant[ae]r?|pul[ae]r?) (?:o video|dez segundos|10 segundos)(?: do video| no video)?", "video_avancar"),
                  (r"(?:volt[ae]r?|retroced[ae]r?) (?:o video|dez segundos|10 segundos)(?: do video| no video)?", "video_voltar"), (r"(?:mostr[ae]r?|quais|ver|abr[aei]r?)(?: sao)? (?:as )?informac\w+ (?:da|dessa) foto", "info_da_foto"),
                  (r"mut[ae]r?(?: (?:o |a )?(?:som|volume|musica|audio|caixinha|tudo))?|(?:fica |modo )?mudo|(?:deix[ae]r?|coloc[ae]r?|poe|bota)(?: (?:o |a )?(?:som|volume|audio|caixinha))? (?:no |em )?mudo|(?:tir[ae]r?|cort[ae]r?) o som|silenci[ae]r?(?: (?:o som|tudo|a caixinha))?", "mudo"),
                  (r"desmut[ae]r?(?: (?:o )?(?:som|volume))?|(?:tir[ae]r?|sa[ir]r?)(?: (?:o )?(?:som|volume))? do mudo|volt[ae]r?(?: com)? o som", "tirar_do_mudo"), (r"(?:par[ae]r?|encerr[ae]r?|termin[ae]r?)(?: de grav\w+| a gravacao)(?: (?:a|da) camera.*)?", "parar_gravacao")):
        if re.fullmatch(rx, p):
            return _f(k)
    if re.fullmatch(r"(?:reinici|reset|recarreg)[aeu]\w* (?:a |o )?(?:interface|tela|painel|visual)(?: da caixinha| do sistema)?", p):
        return [{"pergunta": "Você realmente quer reiniciar a interface?", "sim": ("ajustar", {"o_que": "reiniciar_interface", "valor": ""}), "so_sim": True}]
    if re.fullmatch(r"par[ae]r? de (?:me )?(?:ouvir|escutar)|(?:deslig(?:a|ar|ue)|desativ[ae]r?) (?:o microfone|a deteccao(?: do quiron| do nome)?|o quiron|(?:o )?(?:hey|rei|ei|chamar|chamado)(?: o| do)?(?: quiron)?|a palavra de ativacao)", p):
        return [{"pergunta": "Paro de ouvir? Para voltar, só pelo botão na tela.", "sim": ("ajustar", {"o_que": "parar_de_ouvir", "valor": ""})}]
    m = re.fullmatch(r"(?:(?:vai|ir|abr[aei]r?|mostr[ae]r?|pass[ae]r?) )?(?:(?:para|pra) )?(?:a )?(?:(?P<a>proxima|outra|anterior) pagina|pagina (?P<b>proxima|anterior|\d))", n)
    if m:
        return _f("pagina", (m["a"] or m["b"]).replace("outra", "proxima"))
    # cameras
    m = re.fullmatch(r".*\b(?:camera|gravac\w+)\b.*? as (\d{1,2})(?:(?: ?h(?:oras?)?)?(?: e)? (\d{2}|meia)| ?h(?:oras?)?|h(\d{2}))?(?: da (manha|tarde|noite))?", n)
    if m:
        h = int(m[1]) + (12 if m[4] in ("tarde", "noite") and int(m[1]) < 12 else 0)
        return _f("hora_da_camera", f"{h}:{'30' if m[2] == 'meia' else m[2] or m[3] or '00'}") if h < 24 else None
    m = re.fullmatch(r"(?:(?:mostr[ae]r?|abr[aei]r?|ver) )?(?:o )?(ultimo|proximo|anterior) evento(?: da camera| das cameras)?|(?:(?:mostr[ae]r?|ver) )?(?:o )?evento (anterior|proximo)(?: da camera)?", p)
    if m:
        return _f("evento_da_camera", m[1] or m[2])
    m = re.fullmatch(r"(?:(?:deix[ae]r?|coloc[ae]r?) )?(?:a )?(?:miniatura|camera flutuante) (pequena|media|grande)", p)
    if m:
        return _f("tamanho_da_miniatura", m[1])
    m = re.fullmatch(r"(?:(?P<v>\w+)(?: (?:uma )?foto)? )?(?:a |da |na )?camera (?:(?:d[aeo]s?|n[ao]) )?(?P<x>.+)", p)
    if m:
        x, v = m["x"], m["v"] or "abre"
        lado = re.search(r"\s*(?:(?:mais|um pouco) )*(?:(?:para|pra) )?(?:(?:a|o) )?(cima|baixo|esquerda|direita)$", x)
        mini = re.search(r"\s*(?:em miniatura|na miniatura|pequena|flutuante|no cant\w+|em pip)$", x)
        nome = o[m.start("x"):m.end("x")]
        if re.match(r"(?:vir|gir|mex|mov)", v) and lado:
            return _f("mexer_camera", f"{lado[1]} {x[:lado.start()]}".strip())
        if re.match(r"tir|bat", v) and " foto" in p:
            return _f("foto_da_camera", nome)
        if re.match(r"grav", v):
            return _f("gravar_camera", nome)
        if re.fullmatch(r"abr[aei]r?|mostr[ae]r?|ver|coloc[ae]r?|bota|poe|quero", v):
            return _f("miniatura", nome[:mini.start()]) if mini and mini.start() else None if mini else _f("camera", nome)
        return None
    # pesquisa, links e pastas
    m = re.fullmatch(r"(?:pesquis[ae]r?|procur[ae]r?|procure|busc[ae]r?|busque|bota|coloca) (?:(?:por|sobre|ai) )?(?P<x>.+?) (?:no|na) (?P<onde>google|internet|youtube|web)", p) or re.fullmatch(r"(?:pesquis[ae]r?|procur[ae]r?|busc[ae]r?) (?:no|na) (?P<onde>google|internet|youtube(?! music)|web) (?:(?:por|sobre) )?(?P<x>.+)", p)
    if m and not re.search(r"\bmusicas?\b", p):
        return _f("pesquisar", ("youtube " if m["onde"] == "youtube" else "") + o[m.start("x"):m.end("x")])
    m = re.fullmatch(r"pesquis[ae]r? (?:(?:por|sobre) )?(?P<x>.+?)(?: (?:aqui )?na tela)?", p)
    if m and not re.search(r"\bmusicas?\b|youtube", p):
        return _f("pesquisar", o[m.start("x"):m.end("x")])
    m = re.fullmatch(r"abr[aei]r? (?:o )?(?:link|site) (?:d[aeo] )?(?P<x>.+)", p)
    if m:
        return _f("link", o[m.start("x"):m.end("x")])
    m = re.fullmatch(rf"(?:abr[aei]r?|mostr[ae]r?) (?:(?:a|os|as|meus|minhas) )?(?:pasta (?:de |dos )?)?({'|'.join(LUGARES)})", p)
    if m:
        return _f("arquivos", LUGARES[m[1]])
    m = re.fullmatch(r"(?:abr[aei]r?|mostr[ae]r?) (?:a )?pasta (?:d[aeo]s? )?(?P<x>.+)", p)
    if m:
        return _f("pasta", o[m.start("x"):m.end("x")])
    m = re.fullmatch(r"(?:(?:abr[aei]r?|mostr[ae]r?|vai) )?(?:(?:n?os|as|nas|para os) )?(?:ajustes?|configurac\w+) (?:d[aeo]s? )?(?P<x>.+)", p)
    if m and m["x"] in PAGINAS:
        return _f("pagina_dos_ajustes", PAGINAS[m["x"]])
    m = re.fullmatch(r"(?:\w+ )?(?:o |a )?(?:tamanho|escala|zoom) da tela (?:(?:em|para|pra) )?(\d{2,3})(?: por cento| ?%)?", n)
    if m:
        return _f("tamanho_da_tela", m[1]) if 70 <= int(m[1]) <= 110 else [{"diz": "O tamanho da tela vai de 70 a 110."}]
    m = re.fullmatch(r"(?:us[ae]r?|coloc[ae]r?|poe|bota) (?:a |o )?pagina (?P<x>.+) como (?:tela |pagina )?(?:inicial|inicio)", n)
    if m:
        return _f("pagina_inicial", m["x"])
    m = re.fullmatch(r"(?:us[ae]r?|coloc[ae]r?|poe|bota) (?:o app |o |a |as |os )?(?P<x>.+) como pagina", p)
    if m:
        return _f("usar_como_pagina", m["x"])
    m = re.fullmatch(r"tir[ae]r? a pagina (?:d[aeo]s? )?(?P<x>.+)", p)
    if m:
        return _f("tirar_pagina", m["x"])
    m = re.fullmatch(r"(?:coloc[ae]r?|poe|bota|adicion[ae]r?) (?:o app |o |a |as |os )?(?P<x>.+) (?:na tela inicial|no inicio)", p)
    if m:
        return _f("por_no_inicio", IDS.get(m["x"], m["x"]))
    m = re.fullmatch(r"(?:\w+ )?(?:o )?segundo app (?:por|com|em|pela|pelos|nos|na)? ?(cartoes|gaveta|fileira)", p)
    if m:
        return _f("segundo_app", m[1])
    m = re.fullmatch(r"(?:\w+ )?(?:o )?fundo do efeito (?:(?:com|em|no|do|para|pra)(?: a| o)? )?(?:cor(?:es)? do )?(app|tema)", p)
    if m:
        return _f("fundo_do_efeito", m[1])
    m = re.search(r"\bvelocidade\b(?: da (?:musica|faixa))?(?: (?:para|pra|em|de|no))? (normal|dobro|metade|\d(?: \d{1,2})?|\d e meio|um(?: e (?:meio|meia))?)(?: ?x| vezes)?$", n)
    if m:
        v = m[1].replace("um", "1")
        v = {"normal": "1", "dobro": "2", "metade": "0.5", "1 e meio": "1.5", "1 e meia": "1.5", "1 e 6": "1.5", "1 50": "1.5", "0 50": "0.5"}.get(v, v.replace(" ", "."))
        return _f("velocidade_da_musica", v) if VALORES["velocidade_da_musica"][1](v) else [{"diz": "A velocidade vai de metade ao dobro."}]
    m = re.search(r"\b(?:avisos|notificacoes)\b.*?\b(pequen|medi|grande)[oa]?s?$", p)
    if m:
        return _f("tamanho_dos_avisos", {"pequen": "pequeno", "medi": "medio"}.get(m[1], m[1]))
    m = re.search(r"\b(?:avisos|notificacoes)\b.*?\b(em cima|embaixo|em baixo)\b(?:.*\b(esquerda|direita|centro|meio)\b)?", p)
    if m:
        return _f("lugar_dos_avisos", (m[1].replace("em baixo", "embaixo") + " " + (m[2] or "").replace("meio", "centro")).strip())
    m = re.search(r"\befeito (?:d[aeo] )?(abrir|abertura|inicio|barra|gaveta)\b.*?\b(cresce|mergulho|cartao|onda|vira|pulo|folha|cortina|abre)$", p)
    if m:
        k = "efeito_da_" + m[1] if m[1] in ("barra", "gaveta") else "efeito_de_abrir"
        return _f(k, m[2]) if VALORES[k][1](m[2]) else [{"diz": "Esse efeito não existe aí."}]
    return None


def confere(k, v):
    """-> valor limpo, ou None se nao serve."""
    if k in FIXOS:
        return ""
    v = " ".join(str(v or "").split())[:80]
    return v if k in VALORES and v and VALORES[k][1](v) else None


__all__ = ["ACOES", "FIXOS", "PARA_MODELO", "VALORES", "confere", "entende", "plano"]
