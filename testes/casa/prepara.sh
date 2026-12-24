#!/bin/sh
# Roda na caixinha: motor com aparelhos de mentira em portas proprias, e os caminhos fixos apontando para a copia
C=/opt/cx2casa; m=$C/motor; mkdir -p $m || exit 1
cp $C/ct/opt/dispositivos/*.py $C/ct/opt/dispositivos/catalogo.json $C/testes/dispositivos/*.py $C/testes/integracao/casa.py $C/testes/devtuya/falso_mais.py $m
ln -s /opt/dispositivos/libs $m/libs
sed -i -E "s,/tmp/disp,$m,g; s/\b[14]6([67][0-9][0-9])\b/37\1/g" $m/falso.py; sed -i -E "s/\b47(68[0-3])\b/37\1/g" $m/falso_mais.py
sed -i "s,/opt/multimidia,$C/ct/opt/multimidia,g; s,/opt/quiron,$C/ct/opt/quiron,g; s,/var/lib/multimidia,/tmp/casa-prova/var,g; s,/run/som,/tmp/casa-prova/run,g; s,/etc/multimidia,/tmp/casa-prova/etc,g; s,/etc/caixinha,/tmp/casa-prova/etc,g" $C/ct/opt/caixinha-bt/*.py $C/ct/opt/multimidia/casa_*.py $C/ct/opt/multimidia/conexoes_dados.py
[ -f $C/testes/casa/antes_pc.py ] && sed "s,/var/lib/multimidia,/tmp/casa-prova/var,g; s,/run/som,/tmp/casa-prova/run,g; s,/etc/multimidia,/tmp/casa-prova/etc,g; s,/opt/multimidia,$C/ct/opt/multimidia,g" $C/testes/casa/antes_pc.py > $C/antes_pc.py      # prova da volta de versao
chown -R som $C
