"""A lista unica de acoes. Quem chama (botao, tecla, Quíron, Home Assistant, app do PC) so diz o nome e um valor.
Aqui fica o que o Python faz; o que mexe com a tela vai para qml/Acoes.qml pelo sinal "tela"."""
import re
import unicodedata

from PySide6.QtCore import QObject, Signal, Slot

APELIDOS = {"devtuya": "casa", "tuya local": "casa", "tuya": "casa",      # o app de antes, que agora mora na Casa
            "quiron": "devquiron", "assistente": "devquiron", "assistente de voz": "devquiron",
            "home": "inicio", "tela inicial": "inicio", "youtube music": "ytmusic", "yt music": "ytmusic", "youtube": "ytmusic", "musica": "ytmusic",
            "shortwave": "radio", "camera": "cameras", "frigate": "cameras", "home assistant": "casa", "painel casa": "casa",
            "configuracoes": "ajustes", "configuracao": "ajustes", "navegador": "chromium", "chrome": "chromium", "internet": "chromium",
            "gerenciador de arquivos": "arquivos", "minhas musicas": "musicas", "player de video": "video", "galeria": "fotos", "minhas fotos": "fotos", "monitor do sistema": "monitor", "servidor": "monitor", "sistema": "monitor", "despertador": "relogio", "alarme": "relogio", "bluetooth": "ajustes bluetooth"}
# nome -> o que faz (a mesma lista vai para o Home Assistant e para quem perguntar "acoes" no soquete)
TELA = {"inicio": "Volta para a tela inicial", "central": "Abre ou fecha a central (ou abre numa pagina: casa, links, cameras, wifi, bt, som, tela, avisos)", "avisos": "Mostra os avisos", "gaveta": "Abre ou fecha a gaveta de apps",
        "ajustes": "Abre os Ajustes (pagina opcional)", "descanso": "Modo descanso (escuro | sair)", "modo_musica": "Modo Musica: a musica em tela cheia (abrir | sair | disco, montanhas, barras ou liquido)", "busca": "Busca musica", "pesquisar_falando": "Abre a pesquisa ja ouvindo", "pesquisar": "Abre a pesquisa (vazio), pesquisa no Google (texto) ou no YouTube (youtube texto)", "pasta": "Abre uma pasta da tela inicial pelo nome", "casa_solta": "Solta a Casa na tela (deck, lista ou o id de uma luz)", "flutuante": "Casa solta por cima do app: deck, lista de fixados ou sair", "cheia": "App em tela cheia",
        "pagina": "Vai para uma pagina da tela inicial (numero, nome do app, proxima, anterior; vazio = a da casinha)", "paginas": "Organiza as paginas da tela inicial", "pagina_inicial": "Escolhe qual pagina e a tela inicial (numero ou nome do app)",
        "usar_como_pagina": "Poe um app como pagina da tela inicial (casa, cameras, links...)", "tirar_pagina": "Tira a pagina de um app da tela inicial",
        "minimizar": "Guarda o app que esta na tela", "cantos_tela": "Cantos pretos da tela: caixinha, segundo ou os dois; ligar ou desligar", "cima": "App na metade de cima", "baixo": "App na metade de baixo", "janela": "Solta o app em janela", "proporcao": "Encaixa o app solto numa proporcao (21:9, 16:9, 4:3, 1:1, 9:16; a mesma de novo desfaz)", "outro_monitor": "Manda o app, ou os dois da tela dividida, para outro monitor (nome ou numero; vazio = o proximo)",
        "fechar": "Fecha o app que esta na tela", "bandeja_app": "Abre um app da bandeja pela chave dele", "troca": "Troca de app", "trocavolta": "Troca de app, para tras", "trocafim": "Abre o app escolhido na troca",
        "abrir_minimizado": "Abre um app direto na barra, sem tapar a tela (pelo id)", "app_info": "Informacoes de um app (pelo id)", "guardados": "Abre o painel de fixados, capturas e downloads", "poe_no_inicio": "Poe um app na tela inicial", "esvazia_lixeira": "Pergunta e esvazia a lixeira", "logo": "Mostra a abertura da caixinha", "foto_tela": "Guarda uma foto da tela", "teclado": "Mostra ou esconde o teclado", "escapa": "Fecha o que estiver por cima"}


def limpa(s):
    s = unicodedata.normalize("NFD", str(s or "").lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn").strip()


def liga(v, agora):
    """"on"/"off"/vazio (vazio = o contrario de agora)."""
    v = limpa(v)
    return not agora if not v else v in ("on", "1", "true", "sim", "ligar", "liga", "ligado")


def passo(v, agora):
    """"40" = vai para 40; "+5" e "-5" = soma. None se nao for numero."""
    m = re.fullmatch(r"([+-]?)\s*(\d{1,3})\s*%?", str(v).strip())
    if not m:
        return None
    n = int(m.group(2))
    return max(0, min(100, agora + n if m.group(1) == "+" else agora - n if m.group(1) == "-" else n))


def _velocidade(v):
    """0.25 a 2 (1 e o normal). So o YT Music tem."""
    from nucleo import ytm_vel
    try:
        n = float(str(v).lower().replace(",", ".").replace("x", "").strip() or 1)
        ytm_vel.poe(n)
    except ValueError:
        return "um numero de 0.25 a 2"
    except (ytm_vel.SemPorta, OSError) as e:
        return str(e) or "o YT Music nao respondeu"


class Acoes(QObject):
    tela = Signal(str, str)
    barra = Signal(str)       # "volume" ou "brilho": mostra a barra por cima do app

    def __init__(self, cx):
        super().__init__(cx)
        self.cx, self.mapa = cx, {}
        self._antes = 40
        self.junta({"volume": self._volume, "mudo": self._mudo, "play": lambda v: self._musica("PlayPause"), "tocar": lambda v: self._musica("Play"),
                    "pausar": lambda v: self._musica("Pause"), "proxima": lambda v: self._musica("Next"), "anterior": lambda v: self._musica("Previous"), "velocidade_musica": _velocidade,
                    "abrir": self._abrir, "aviso": lambda v: cx.aviso.emit(str(v)[:120])})

    def junta(self, mapa):
        """Outros modulos poem aqui as acoes deles: nome -> funcao(valor). Devolver texto = deu errado."""
        self.mapa.update(mapa)

    def nomes(self):
        return sorted({*self.mapa, *TELA})

    @Slot(str, result=str)
    @Slot(str, str, result=str)
    def faz(self, nome, valor=""):
        nome = limpa(nome).replace(" ", "_")
        if nome in self.mapa:
            try:
                return self.mapa[nome](valor) or "ok"
            except Exception as e:
                print("acao:", nome, type(e).__name__, e, flush=True)
                return "nao deu certo"
        if nome in TELA:
            self.tela.emit(nome, str(valor))
            return "ok"
        return "acao desconhecida"

    # -- som
    def _volume(self, v):
        n = passo(v, self.cx._vol)
        if n is None:
            return "volume invalido"
        self.cx.mudaVolume(n)
        self.barra.emit("volume")

    def _mudo(self, _v):
        if self.cx._vol:
            self._antes = self.cx._vol
        self.cx.mudaVolume(0 if self.cx._vol else self._antes)
        self.barra.emit("volume")

    def _musica(self, metodo):
        self.cx.mpris.chama(metodo)
        self.barra.emit("musica")

    # -- apps: pelo id, pelo nome ou por um apelido falado
    def _abrir(self, nome):
        n = limpa(nome)
        ids = {a["id"]: a["id"] for a in self.cx._apps}
        nomes = {limpa(a["nome"]): a["id"] for a in self.cx._apps}
        alvo = ids.get(nome) or APELIDOS.get(n) or nomes.get(n) or next((i for x, i in {**APELIDOS, **nomes}.items() if len(n) > 2 and (n in x or x in n)), None)
        if n == "inicio" or alvo == "inicio":
            return self.faz("inicio")
        if n in ("painel", "drawer"):
            return self.faz("central" if n == "painel" else "gaveta")
        if not alvo:
            return f"nao achei {nome}"
        if alvo.startswith("ajustes"):
            return self.faz("ajustes", alvo[8:])
        self.tela.emit("abrir", alvo)
