"""Frases que, ditas sozinhas, encerram a conversa. Dentro de um pedido ("parar a musica") nao valem."""
import re, unicodedata

_FRASE = (r"par[ae]r?|pode parar|para (ai|com isso)|stop|tchau|chega|ja chega|cancel[ae]r?|encerr[ae]r?|fech[ae]r?|sair|finaliz[ae]r?|"
          r"termin[ae]r?|encerr[ae]r? (a )?conversa|ate (logo|mais|amanha)|deixa( (pra|para) la| quieto)?|esquece|silencio|quiet[ao]|fica quiet[ao]|"
          r"(e )?(so|era so) isso|nada( nao)?|mais nada|(nao )?(muito )?obrigad[ao]|nao valeu|valeu|falou|bye")
_FIM = re.compile(rf"^(kronos |cronos )?({_FRASE})( ({_FRASE}))*( kronos| cronos)?( por favor)?$")


def encerra(texto):
    t = "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn")
    return bool(_FIM.match(" ".join(re.sub(r"[^a-z0-9 ]+", " ", t).split())))
