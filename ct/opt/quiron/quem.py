"""Quem a IA e: nome, jeito, o que faz e instrucoes, escritos pela pessoa no app Quiron.
Vale so na passada de conversa e na que le a pesquisa, as duas sem ferramenta a vista: nenhum texto daqui muda o que pode ser acionado, nem quem pode pedir."""
import json
import os
import re

import chamado
import lugares

CAMPOS = {"nome": 24, "jeito": 300, "faz": 300, "regras": 500}


def _onde():
    return os.path.join(os.environ.get("STATE_DIRECTORY") or os.path.dirname(lugares.SOQUETE), "quem.json")


def arruma(d):
    """So os campos conhecidos, no tamanho certo. Levanta ValueError se nao for um dicionario de textos."""
    if not isinstance(d, dict) or any(not isinstance(d.get(k, ""), str) for k in CAMPOS):
        raise ValueError("quem")
    r = {k: "\n".join(x for x in (" ".join("".join(c if c.isprintable() else " " for c in l).split()) for l in d.get(k, "").split("\n")) if x)[:n].strip() for k, n in CAMPOS.items()}
    r["nome"] = " ".join(re.sub(r"[^\w '-]", " ", r["nome"]).split())
    return r


def le():
    try:
        with open(_onde(), encoding="utf8") as f:
            return arruma(json.load(f))
    except (OSError, ValueError):
        return dict.fromkeys(CAMPOS, "")


def guarda(d):
    """-> o que ficou guardado. Levanta OSError ou ValueError, e o de antes continua valendo."""
    r, p = arruma(d), _onde()
    with open(p + ".novo", "w", encoding="utf8") as f:
        json.dump(r, f, ensure_ascii=False)
        f.flush(); os.fsync(f.fileno())
    os.replace(p + ".novo", p)
    return r


def apresenta(q):
    """O comeco da conversa com a IA. Sem nome escrito, vale o da palavra que chama."""
    q = q or {}
    nome = chamado.nome(q)
    jeito = "" if q.get("jeito") else ": simpático, esperto e bem-humorado"
    t = (f"Seu nome é {nome}. Você é assistente de voz de uma casa brasileira{jeito}. " if q.get("nome") or nome != chamado.PADRAO else f"Você é o Quíron, assistente de voz de uma casa brasileira{jeito}. ")
    for k, rotulo in (("jeito", "Quem você é e o seu jeito"), ("faz", "O que você faz"), ("regras", "Instruções de quem mora na casa")):
        if q.get(k):
            t += f"{rotulo}: {' '.join(q[k].split())}{'' if q[k][-1] in '.!?' else '.'} "
    return t
