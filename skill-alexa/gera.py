#!/usr/bin/env python3
"""Escreve o modelo de fala da skill a partir dos verbos de ct/opt/alexa/skill.py, para os dois nunca discordarem."""
import json
import os
import sys

A = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(A, "../ct/opt/alexa")); sys.dont_write_bytecode = True
from skill import NOME, PRONTAS, VERBOS  # noqa: E402

BUSCA = "AMAZON.SearchQuery"


def modelo():
    ints = [{"name": f"AMAZON.{n}Intent", "samples": []} for n in ("Cancel", "Help", "Stop", "NavigateHome", "Fallback")]
    # Livre: a frase que vem depois do "Diga." nao precisa de apoio (amostra do campo); fora disso, precisa
    ints.append({"name": "Livre", "slots": [{"name": "pedido", "type": BUSCA, "samples": ["{pedido}"]}], "samples": ["por favor {pedido}", "eu quero {pedido}"]})
    ints += [{"name": n, "slots": [{"name": "pedido", "type": BUSCA}], "samples": [f"{v} {{pedido}}" for v in vs]} for n, (_, vs) in VERBOS.items()]
    ints.append({"name": "Pronta", "slots": [{"name": "frase", "type": "FRASE"}], "samples": ["{frase}"]})
    return {"interactionModel": {
        "languageModel": {"invocationName": NOME, "intents": ints, "types": [{"name": "FRASE", "values": [{"name": {"value": f}} for f in PRONTAS]}]},
        "dialog": {"delegationStrategy": "SKILL_RESPONSE", "intents": [{"name": "Livre", "confirmationRequired": False, "prompts": {}, "slots": [
            {"name": "pedido", "type": BUSCA, "confirmationRequired": False, "elicitationRequired": True, "prompts": {"elicitation": "Elicit.Livre.pedido"}}]}]},
        "prompts": [{"id": "Elicit.Livre.pedido", "variations": [{"type": "PlainText", "value": "Diga."}]}]}}


def manifesto(endereco="https://TROQUE-PELO-SEU-SUBLINK/alexa"):
    return {"manifest": {"manifestVersion": "1.0", "apis": {"custom": {"endpoint": {"uri": endereco, "sslCertificateType": "Trusted"}}},
                         "publishingInformation": {"isAvailableWorldwide": False, "distributionCountries": ["BR"], "distributionMode": "PRIVATE", "category": "SMART_HOME",
                                                   "locales": {"pt-BR": {"name": "Caixinha", "summary": "Assistente da caixinha", "description": "Uso pessoal. Leva o pedido para a caixinha de casa.",
                                                                         "examplePhrases": [f"Alexa, falar com {NOME}"], "keywords": []}}}}}


if __name__ == "__main__":
    for arq, d in (("skill.json", manifesto()), ("interactionModels/custom/pt-BR.json", modelo())):
        with open(os.path.join(A, "skill-package", arq), "w", encoding="utf8", newline="\n") as f:
            json.dump(d, f, ensure_ascii=False, indent=2); f.write("\n")
