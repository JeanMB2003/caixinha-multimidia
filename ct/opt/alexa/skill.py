"""O que a Alexa manda vira frase para o Quiron, e a resposta dele vira fala da Alexa. Aqui nao ha rede: so texto entra e sai.
A Alexa nunca entrega o som, so a frase ja transcrita por ela. Por isso o Whisper fica de fora."""
import hashlib
import re
import time

from quiron import plano

NOME = "minha caixinha"
PRAZO, AVISO = 6.8, 2.0      # segundos: a Alexa desiste em 8, contando a internet; depois do aviso ela diz "so um instante"
# a Alexa so aceita frase livre junto de uma palavra de apoio. Ela nao devolve essa palavra: cada verbo tem a sua intencao, e aqui ele volta para a frase
VERBOS = {
    "Acende": ("acende", ["acende", "acenda", "acender"]), "Apaga": ("apaga", ["apaga", "apague", "apagar"]),
    "Liga": ("liga", ["liga", "ligue", "ligar"]), "Desliga": ("desliga", ["desliga", "desligue", "desligar"]),
    "Toca": ("toca", ["toca", "toque", "tocar", "quero ouvir"]), "Abre": ("abre", ["abre", "abra", "abrir", "mostra", "mostrar"]),
    "Aumenta": ("aumenta", ["aumenta", "aumente", "aumentar"]), "Abaixa": ("abaixa", ["abaixa", "abaixe", "abaixar", "diminui", "diminuir"]),
    "Volume": ("volume", ["volume", "volume em", "volume para"]), "Coloca": ("coloca", ["coloca", "coloque", "colocar", "bota", "põe"]),
    "Marca": ("marca", ["marca", "marque", "marcar", "cria", "criar"]), "Cancela": ("cancela", ["cancela o", "cancela a", "cancelar o", "cancelar a"]),
    "Pergunta": ("", ["pergunta", "pergunte", "responde", "me diz", "me fala", "me explica", "quero saber"]),
    "Pesquisa": ("pesquisa", ["pesquisa", "pesquise", "pesquisar", "procura", "procurar"]), "Idade": ("qual a idade", ["qual a idade", "qual é a idade", "a idade"]),
    # perguntas soltas: a palavra que comeca a pergunta volta para a frase
    "Quem": ("quem", ["quem"]), "OQue": ("o que", ["o que"]), "Qual": ("qual", ["qual"]), "Quais": ("quais", ["quais"]), "Quando": ("quando", ["quando"]), "Onde": ("onde", ["onde"]),
    "Como": ("como", ["como"]), "Quanto": ("quanto", ["quanto"]), "Quantos": ("quantos", ["quantos"]), "Quantas": ("quantas", ["quantas"]), "PorQue": ("por que", ["por que", "porque"]), "Conta": ("conta", ["conta", "conte", "me conta", "me conte", "contar"])}
# frases inteiras que nao tem o que preencher. A Alexa aceita outras parecidas com estas
PRONTAS = ["que horas são", "pausa a música", "pausa", "continua a música", "próxima música", "música anterior", "quais luzes estão acesas", "apaga tudo", "acende tudo",
           "acende a luz", "apaga a luz", "sim", "não", "pode", "isso", "todas", "a da sala", "a da cozinha", "a do quarto", "e aí", "aumenta o volume", "abaixa o volume", "pesquise", "pode pesquisar"]
ONDE = r"(?:voce|este echo|esse echo|esta alexa|essa alexa|aqui) (?:esta|ta|fica|e) (?:n[oa] |[oa] )?(.{2,30})"
LUZ_SOLTA = r"((?:acend|apag|lig|deslig)\w*(?: a| as)? (?:luz|luzes))(?: daqui| aqui| deste comodo)?"

# a Alexa nao escreve o "?", e o Quiron usa ele para saber que e pergunta
PERGUNTA = re.compile(r"(?:(?:e|mas|entao) )?(?:(?:em|de|por|para|com) )?(?:quem|qual|quais|quando|onde|como|quant[oa]s?|o que|por ?que|que (?:ano|dia|horas?|idade))\b.* .+")
OUVIDO = [(re.compile(r"^(?:(?:pesquis\w+|procur\w+) )?agendar (?=d[aeo] )", re.I), "qual a idade ")]      # "a idade da Xuxa" chega como "agendar da xuxa"


def arruma(s):
    s = re.sub(r"\b4\s?\.?\s?[ºo°](?=\s|$)", "quarto", " ".join(str(s or "").split()))      # a Alexa escreve "4.º" quando ouve "quarto"
    return s.strip(" .,!?")[:300]


def fala(texto, fica=False, sessao=None, ouve=False):
    """ouve: a proxima frase vem livre, sem palavra de apoio."""
    r = {"outputSpeech": {"type": "PlainText", "text": texto[:900]}, "shouldEndSession": not fica}
    if fica:
        r["reprompt"] = {"outputSpeech": {"type": "PlainText", "text": "Mais alguma coisa?"}}
        if ouve:
            r["directives"] = [{"type": "Dialog.ElicitSlot", "slotToElicit": "pedido", "updatedIntent": {"name": "Livre", "confirmationStatus": "NONE", "slots": {"pedido": {"name": "pedido", "confirmationStatus": "NONE"}}}}]
    return {"version": "1.0", "sessionAttributes": sessao or {}, "response": r}


def frase(pedido):
    """A frase como a pessoa disse, a partir da intencao que a Alexa escolheu."""
    i = pedido.get("intent") or {}
    v = next((s.get("value") for s in (i.get("slots") or {}).values() if s.get("value")), "")
    verbo = VERBOS.get(i.get("name"), ("",))[0]
    f = arruma(f"{verbo} {v}") if v else ""
    for errado, certo in OUVIDO:
        f = errado.sub(certo, f)
    return f + "?" if PERGUNTA.fullmatch(plano(f)) else f


def aviso_de(pedido):
    """O que a Alexa diz enquanto espera."""
    return "Estou pesquisando, só um instante." if re.search(r"\b(pesquis|procur|busc|busqu)", plano(frase(pedido))) else "Só um instante."


class Skill:
    def __init__(self, quiron, comodos, instante=lambda pedido: None, prazo=PRAZO, aviso=AVISO):
        """quiron.pede(texto, conversa) -> pedido com espera(s) e resposta; instante(envelope): manda a Alexa dizer "so um instante"."""
        self.quiron, self.comodos, self.instante, self.prazo, self.aviso = quiron, comodos, instante, prazo, aviso

    def atende(self, e, ini=None):
        ini = time.monotonic() if ini is None else ini
        q, s = e.get("request") or {}, e.get("session") or {}
        t, nova, guarda = q.get("type"), bool(s.get("new")), s.get("attributes") or {}
        aberta = bool(guarda.get("aberta"))
        if t == "LaunchRequest":
            return fala("Diga.", True, {"aberta": True}, True)
        if t != "IntentRequest":
            return {"version": "1.0", "response": {}}      # fim da sessao: a Alexa nao aceita fala aqui
        nome = (q.get("intent") or {}).get("name")
        if nome in ("AMAZON.StopIntent", "AMAZON.CancelIntent", "AMAZON.NavigateHomeIntent"):
            return fala("Até mais.")
        if nome == "AMAZON.HelpIntent":
            return fala("Pergunte o que quiser, ou peça uma luz, uma música, o volume ou um temporizador. Diga também: você está na cozinha, para eu saber qual luz é daqui.", True, {"aberta": True}, True)
        f = frase(q)
        if not f:
            return fala("Não entendi. Diga de novo.", True, {"aberta": True}, True)
        return self._pede(e, f, ini, aberta or not nova, guarda)

    def _pede(self, e, f, ini, aberta, guarda):
        conversa = hashlib.sha256(str((e.get("session") or {}).get("sessionId")).encode()).hexdigest()[:12]
        p, eco = plano(f), (((e.get("context") or {}).get("System") or {}).get("device") or {}).get("deviceId") or ""
        if guarda.get("marca") and re.fullmatch(r"(e ai|e entao|sim|pode|conta|fala|quero|terminou|ja|claro|ok|isso)( (agora|ai|entao|sim|pode|quero|conta|fala|terminou|para mim|pra mim|por favor))*", p):
            x = self.quiron.antigo(guarda["marca"])
            if x:
                return self._espera(e, x, ini, aberta)
        m = re.fullmatch(ONDE, p)
        if m and eco:
            onde = f[m.start(1):m.end(1)]
            self.comodos.poe(eco, onde)
            return fala(f"Certo. Este Echo fica em: {onde}.", aberta, {"aberta": True} if aberta else None, True)
        m = re.fullmatch(LUZ_SOLTA, p)
        if m and self.comodos.de(eco):      # "apaga a luz" dito no quarto e a do quarto
            f = f"{f[:m.end(1)]} de {self.comodos.de(eco)}"
        return self._espera(e, self.quiron.pede(f, conversa), ini, aberta)

    def _espera(self, e, x, ini, aberta):
        if not x.espera(self.aviso - (time.monotonic() - ini)):
            self.instante(e)
            if not x.espera(self.prazo - (time.monotonic() - ini)):
                return fala("Ainda estou procurando a resposta. Quer que eu conte agora?", True, {"aberta": True, "marca": x.marca}, True)
        if x.resposta is None:
            return fala("O Quíron não está respondendo na caixinha.")
        fica = aberta or x.pergunta or x.conversa
        return fala(x.resposta, fica, {"aberta": True} if fica else None, True)
