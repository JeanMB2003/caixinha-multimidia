#!/bin/bash
# roda na caixinha: motor com aparelhos de mentira em portas proprias, e a interface apontando para a copia
C=/opt/cx2tuya; O=$C/ct/opt; m=$C/motor; mkdir -p $m
cp $O/dispositivos/*.py $O/dispositivos/catalogo.json $C/testes/dispositivos/*.py $C/testes/devtuya/casa.py $C/testes/devtuya/falso_mais.py $m; ln -s /opt/dispositivos/libs $m/libs
sed -i -E "s,/tmp/disp,$m,g; s/\b16(6[67][0-9]|700)\b/47\1/g" $m/falso.py
cp /opt/caixinha2/libtela.so $O/caixinha2/; cp /opt/caixinha2/musica/*.so $O/caixinha2/musica/
cd $O || exit 1; sed -i "s,/opt/caixinha2,$O/caixinha2,g;s,/opt/multimidia,$O/multimidia,g;s,127.0.0.1:8095,127.0.0.1:9,g" $(grep -rlE "/opt/caixinha2|/opt/multimidia|127.0.0.1:8095" caixinha2 multimidia --include=*.py --include=*.qml --include=*.sh)
# nada da casa de verdade: um aviso real de camera cobriu a tela no meio da prova e o toque caiu nele
sed -i -E "s,/etc/(caixinha/mqtt|multimidia/frigate)\.env,/nao-existe/x.env,g" $(grep -rlE "/etc/(caixinha/mqtt|multimidia/frigate)\.env" caixinha2 multimidia --include=*.py)
# nem a voz: alguem falou com o assistente e a faixa cobriu os botoes
sed -i "s,/run/voz/,/nao-existe/,g;s,127.0.0.1:6055,127.0.0.1:9,g" caixinha2/partes/voz.py; chown -R som /opt/cx2tuya
