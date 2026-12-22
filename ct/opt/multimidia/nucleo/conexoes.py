"""Enderecos escolhidos no app Conexoes."""


def conexao(k, padrao):  # app Conexoes (/etc/multimidia/conexoes.env)
    try:
        for _l in open("/etc/multimidia/conexoes.env", encoding="utf8"):
            _k, _, _v = _l.strip().partition("=")
            if _k == k and _v.strip():
                return _v.strip()
    except OSError:
        pass
    return padrao
