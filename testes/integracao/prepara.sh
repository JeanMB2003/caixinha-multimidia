#!/bin/sh
# Roda na caixinha: monta duas copias do motor com aparelhos de mentira (portas proprias), para as provas correrem ao mesmo tempo
C=/opt/cx2integra; m=$C/motor; mkdir -p $m || exit 1
cp $C/ct/opt/dispositivos/*.py $C/ct/opt/dispositivos/catalogo.json $C/ct/opt/quiron/luzes.py $C/ct/opt/quiron/texto.py $C/ct/opt/quiron/lugares.py $C/testes/dispositivos/*.py $m
ln -s /opt/dispositivos/libs $m/libs
cp -a $m ${m}2
cp -a $m ${m}3
# portas proprias: outro agente pode estar rodando a mesma prova com as de sempre
sed -i -E "s,/tmp/disp,$m,g; s/\b16(6[67][0-9]|700)\b/27\1/g" $m/falso.py $m/troca_prova.py
sed -i -E "s,/tmp/disp,${m}2,g; s/\b16(6[67][0-9]|700)\b/17\1/g" ${m}2/falso.py
sed -i -E "s,/tmp/disp,${m}3,g; s/\b16(6[67][0-9]|700)\b/18\1/g" ${m}3/falso.py
chown -R som $m ${m}2 ${m}3
