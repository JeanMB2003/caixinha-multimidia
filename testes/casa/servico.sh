#!/bin/sh
# Na copia: o endereco do caixinha-bt vem do conexoes.env de verdade. Aqui passa a valer so o fixo: porta 9 (ninguem) ou a do servico de mentira. uso: servico.sh [porta]
cd /opt/cx2casa/ct/opt/caixinha2 || exit 1
sed -i -E "s,conexao\(\"MA_URL\",conexao(\"MA_URL_PROVA\",; s,127\.0\.0\.1:(8095|9|37795)\",127.0.0.1:${1:-9}\"," acoes/midia.py widgets/redes.py
! grep -q '"MA_URL"' -r . --include=*.py && [ "$(grep -h '^API =' acoes/midia.py widgets/redes.py | grep -c ":${1:-9}\"")" = 2 ]
