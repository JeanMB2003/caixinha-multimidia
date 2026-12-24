"""Frases que, ditas sozinhas, encerram a conversa. Dentro de um pedido ("parar a musica") nao valem."""
import re, unicodedata

_FRASE = (r"par[ae]r?|pode parar|para (ai|com isso)|stop|tchau|chega|ja chega|cancel[ae]r?|encerr[ae]r?|fech[ae]r?|sair|finaliz[ae]r?|"
          r"termin[ae]r?|encerr[ae]r? (a )?conversa|ate (logo|mais|amanha)|deixa( (pra|para) la| quieto)?|esquece|silencio|quiet[ao]|fica quiet[ao]|"
          r"(e )?(so|era so) isso|nada( nao)?|mais nada|(nao )?(muito )?obrigad[ao]|nao valeu|valeu|falou|bye")
_FIM = re.compile(rf"^(kronos |cronos )?({_FRASE})( ({_FRASE}))*( kronos| cronos)?( por favor)?$")


def encerra(texto):
    t = "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn")
    return bool(_FIM.match(" ".join(re.sub(r"[^a-z0-9 ]+", " ", t).split())))


# a lista de dicas do Whisper (dicas.conf, no servidor da IA). Com som confuso ele a repete, em vez de dizer que nao entendeu
_DICAS = set("palavras luz da do cozinha quarto spot soundbar ht s400 caixa de som saida bluetooth proxima musica anterior pausa volume luan santana youtube music new york telegram whatsapp comandos voz caixinha despausar".split())


def repete_dicas(texto):
    """"Luan Santana, YouTube Music, New York, Telegram": ninguem disse isso. "Toca Luan Santana" e pedido."""
    t = "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn")
    p = re.findall(r"[a-z0-9]+", t)
    return p[:1] == ["palavras"] or len(p) >= 5 and texto.count(",") >= 2 and sum(x in _DICAS for x in p) >= .7 * len(p)
