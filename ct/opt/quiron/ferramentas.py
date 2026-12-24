"""A lista fechada do que o Quiron pode fazer. Regra e modelo so produzem chamadas daqui, e toda chamada passa por valida().
Nao ha terminal, energia, portao, fechadura nem apagar arquivos: o que nao esta aqui nao existe para ele."""
import re

import ajustes
import opcoes
from texto import palavras

MUSICA = {"pausar": "Pausei.", "continuar": "Continuando.", "proxima": "Próxima música.", "anterior": "Música anterior."}
MAXIMO = 4      # chamadas por pedido


def _f(nome, sobre, props, obriga):
    return {"type": "function", "function": {"name": nome, "description": sobre, "parameters": {"type": "object", "properties": props, "required": obriga}}}


PARA_MODELO = [
    _f("tocar_musica", "Procura uma música, artista ou estilo no YouTube Music e toca", {"busca": {"type": "string", "description": "O que procurar"}}, ["busca"]),
    _f("controlar_musica", "Pausa, continua ou troca a música que está tocando", {"acao": {"type": "string", "enum": list(MUSICA), "description": "pausar: parar, dar um tempo, segurar. proxima: passar para outra, não gostou desta"}}, ["acao"]),
    _f("mudar_volume", "Muda o volume do som. Com número dito, use ele: '40'. Sem número, não pergunte: use '+10' para aumentar e '-10' para diminuir", {"valor": {"type": "string"}}, ["valor"]),
    _f("abrir_app", "Abre, mostra ou leva para um aplicativo da tela: câmeras, relógio, YouTube Music, rádio, fotos, arquivos, links, casa, ajustes, navegador e outros", {"nome": {"type": "string"}}, ["nome"]),
    _f("luzes", "Acende e apaga lâmpadas, quantas forem, numa chamada só", {
        "acender": {"type": "array", "items": {"type": "string"}, "description": "Nomes, da lista de lâmpadas da casa, das que é para acender"},
        "apagar": {"type": "array", "items": {"type": "string"}, "description": "Nomes, da lista de lâmpadas da casa, das que é para apagar"},
        "nao_existem": {"type": "array", "items": {"type": "string"}, "description": "Lâmpadas pedidas que não estão na lista da casa"}}, []),
    _f("saida_de_som", "Conecta um aparelho Bluetooth já pareado, ou muda por onde o som sai (soundbar, HT-S400, caixas de som)", {"aparelho": {"type": "string"}}, ["aparelho"]),
    _f("ajustar", "Liga, desliga ou mostra uma coisa da própria tela", {"o_que": {"type": "string", "enum": ajustes.PARA_MODELO}}, ["o_que"])]
NOMES = {f["function"]["name"] for f in PARA_MODELO} - {"luzes"} | {"luz"}      # "luzes" e so o jeito de o modelo pedir: vira uma "luz" para cada (modelo.py)
SO_REGRA = {"temporizador", "alarme", "apagar_alarme", "parar_alarme", "perguntar", "mover_camera", "opcao_camera", "girar_camera", "opcao_luz"}      # o modelo nao chama: erraria a hora



def camera(pontos):
    """So vai para o modelo quando ha posicoes guardadas, com os nomes delas."""
    return _f("virar_camera", "Vira a câmera da casa para uma posição guardada", {"posicao": {"type": "string", "enum": list(dict.fromkeys(p["nome"] for p in pontos))}}, ["posicao"])


# quem pede de fora (Alexa, ou origem que ninguem conhece) so alcanca o que esta aqui; ferramenta nova nasce proibida
DE_CASA = {"", "app", "microfone"}
FORA = {"luz", "tocar_musica", "controlar_musica", "mudar_volume", "temporizador", "alarme", "apagar_alarme", "parar_alarme"}
FORA_AJUSTES = {"mudo", "tirar_do_mudo", "adiar_alarme"}
FORA_PERGUNTAS = {"alarmes", "temporizador", "musica", "volume"}
FORA_APPS = {"youtube music", "yt music", "youtube", "musica", "musicas", "minhas musicas", "radio", "relogio", "video", "videos"}      # exato: a tela aceita pedaco de nome. Cameras, fotos e Casa nao entram


def de_fora(nome, args):
    k = args.get("o_que")
    return nome in FORA or nome == "ajustar" and k in FORA_AJUSTES or nome == "perguntar" and k in FORA_PERGUNTAS or nome == "abrir_app" and " ".join(palavras(args.get("nome", ""))) in FORA_APPS


def passo_de_fora(x):
    """Um passo inteiro, com o que ele faria se a pessoa respondesse a pergunta."""
    if x.get("so_casa"):      # conversa sobre a camera: de fora, a mesma recusa de sempre
        return False
    return all(de_fora(*f) for f in [x.get("faz"), x.get("sim"), *(x.get("escolhe") or {}).values()] if f)


class Invalida(ValueError):
    pass


def _texto(v, n):
    if not isinstance(v, str):
        raise Invalida("argumento torto")
    v = " ".join("".join(c if c.isprintable() else " " for c in v).split())
    if not v or len(v) > n or not palavras(v):
        raise Invalida("argumento vazio ou grande demais")
    return v


def valida(nome, args):
    """Devolve (nome, args limpos) ou levanta Invalida. Argumento a mais e jogado fora."""
    if nome not in NOMES | SO_REGRA or not isinstance(args, dict):
        raise Invalida("ferramenta fora da lista")
    if nome == "tocar_musica":
        return nome, {"busca": _texto(args.get("busca"), 120)}
    if nome == "abrir_app":
        return nome, {"nome": _texto(args.get("nome"), 60)}
    if nome == "controlar_musica":
        if args.get("acao") not in MUSICA:
            raise Invalida("acao de musica desconhecida")
        return nome, {"acao": args["acao"], **({"abre": True} if args.get("abre") is True and args["acao"] == "continuar" else {})}
    if nome == "saida_de_som":
        q = args.get("quer", "usar")
        if q not in ("usar", "desconectar", "saida", "lista"):
            raise Invalida("pedido de som desconhecido")
        return nome, {"quer": q, "aparelho": _texto(args["aparelho"], 60) if args.get("aparelho") else ""}
    if nome in ("opcao_camera", "girar_camera", "opcao_luz"):
        a = opcoes.confere(nome, args)
        if not a:
            raise Invalida("opcao fora da lista")
        return nome, a
    if nome == "mover_camera":
        return nome, {"posicao": _texto(args.get("posicao"), 60), "id": _texto(args.get("id"), 40)}
    if nome == "perguntar":
        if args.get("o_que") not in ajustes.PERGUNTAS:
            raise Invalida("pergunta fora da lista")
        return nome, {"o_que": args["o_que"]}
    if nome == "ajustar":
        k = args.get("o_que")
        v = ajustes.confere(k, args.get("valor")) if isinstance(k, str) else None
        if v is None:
            raise Invalida("ajuste fora da lista")
        return nome, {"o_que": k, "valor": v}
    if nome == "mudar_volume":
        v = args.get("valor")
        v = str(int(v)) if isinstance(v, (int, float)) and not isinstance(v, bool) else str(v or "").replace(" ", "").rstrip("%")
        if not re.fullmatch(r"[+-]?\d{1,3}", v) or not 0 <= abs(int(v)) <= 100 or v in ("+0", "-0"):
            raise Invalida("volume fora de 0 a 100")
        return nome, {"valor": v}
    if nome == "temporizador":
        d = args.get("segundos")
        if type(d) is not int or not 0 < d <= 86400:
            raise Invalida("tempo fora de 1 segundo a 24 horas")
        return nome, {"segundos": d, "nome": _texto(args["nome"], 40) if args.get("nome") else ""}
    if nome in ("alarme", "apagar_alarme"):
        if not re.fullmatch(r"([01]?\d|2[0-3]):[0-5]\d", str(args.get("hora"))):
            raise Invalida("hora torta")
        return nome, {"hora": args["hora"]}
    if nome == "parar_alarme":
        return nome, {"qual": "temporizador" if args.get("qual") == "temporizador" else "alarme"}
    if not isinstance(args.get("ligar"), bool):
        raise Invalida("acender ou apagar?")
    return nome, {"nome": _texto(args.get("nome"), 60), "ligar": args["ligar"]}
