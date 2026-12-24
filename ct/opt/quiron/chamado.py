"""O nome do assistente: o que a pessoa escreveu ou, sem isso, o da palavra que chama ("Okay Nabu" -> Nabu). So le: nao muda a ativacao.
Quem mais quiser o nome (a tela, o app do Windows, a telinha) le "nome" em /run/voz/estado.json, ou chama nome() daqui."""
import glob
import json
import os
import re

import quem

PADRAO = "Quíron"
PREF = os.environ.get("QUIRON_VOZ_PREF", "/var/lib/voz/preferences.json")
PALAVRAS = os.environ.get("QUIRON_VOZ_PALAVRAS", "/opt/voz/lva/wakewords")
_nomes = {}      # palavra guardada -> como ela se escreve ("hey_quiron" nao tem o acento)


def _escrita(x):
    ident = x.get("file_id") if isinstance(x, dict) else x
    if not isinstance(ident, str) or not re.fullmatch(r"[\w .-]+", ident):
        return ""
    if ident not in _nomes:
        for f in sorted(glob.glob(os.path.join(PALAVRAS, "*", "*", glob.escape(ident) + ".json"))):
            try:
                with open(f, encoding="utf8") as a:
                    _nomes[ident] = str(json.load(a)["wake_word"])
                break
            except (OSError, ValueError, KeyError, TypeError):
                pass
    return _nomes.get(ident) or ident.replace("_", " ")


def palavra():
    """A primeira palavra em uso, "" se ele nao acorda pelo nome."""
    try:
        with open(PREF, encoding="utf8") as f:
            l = json.load(f).get("active_wake_words") or []
        return next((t for x in l if x and (t := _escrita(x))), "")
    except (OSError, ValueError, AttributeError, TypeError):
        return ""


def da_palavra(p):
    """"Hey Quíron" -> Quíron. Igual a chamado() de qml/ajustes/Palavras.js."""
    p = re.sub(r"^.* - ", "", p).replace(" (OWW)", "").replace("_", " ").strip()
    p = re.sub(r"^(?:hey|okay|ok|ei|oi) (?=\S)", "", p, flags=re.I)
    return p[:1].upper() + p[1:] or PADRAO


def nome(q=None):
    """q: o que ja foi lido de quem.json, se ja foi."""
    return (quem.le() if q is None else q).get("nome") or da_palavra(palavra())
