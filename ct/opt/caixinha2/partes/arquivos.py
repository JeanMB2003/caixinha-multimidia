"""Ajustes guardados em /var/lib/multimidia (os mesmos arquivos da interface antiga)."""
import json
import os

VAR = os.environ.get("CX_VAR", "/var/lib/multimidia")      # os testes usam uma copia
RUN = os.environ.get("XDG_RUNTIME_DIR", "/run/som")


def le(nome, padrao):
    try:
        with open(os.path.join(VAR, nome)) as f:
            return json.load(f)
    except (OSError, ValueError):
        return padrao


def grava(nome, dados):
    """Grava inteiro ou nada: queda de luz no meio nao estraga o arquivo."""
    p = os.path.join(VAR, nome)
    try:
        with open(p + ".tmp", "w") as f:
            json.dump(dados, f, ensure_ascii=False)
        os.replace(p + ".tmp", p)
    except OSError as e:
        print(nome, e, flush=True)
