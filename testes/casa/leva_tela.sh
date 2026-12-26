#!/bin/sh
# Depois de leva.sh: a interface de verdade numa tela virtual, lendo a casa do motor com aparelhos de mentira e sem Home Assistant. Uma por vez. Fotos em $1
# COR=1: a pagina da luz de cores (a copia abre direto nela); COR_Y=altura da faixa para tocar
: "${PROXMOX:?diga o endereco do Proxmox}"; C=/opt/cx2casa
um() { ssh -o BatchMode=yes "root@$PROXMOX" "pct exec 113 -- $*"; }
um "sh -c 'for p in /proc/[0-9]*/environ; do tr \"\\0\" \"\\n\" < \$p 2>/dev/null | grep -qx WLR_BACKENDS=headless && exit 9; done; exit 0'" || { echo "outra tela virtual esta aberta: espere"; exit 9; }
um "sh -c 'O=$C/ct/opt; cp /opt/caixinha2/libtela.so \$O/caixinha2/; cp /opt/caixinha2/musica/*.so \$O/caixinha2/musica/; cd \$O/caixinha2; sed -i s,/opt/caixinha2,\$O/caixinha2,g\;s,/opt/multimidia,\$O/multimidia,g\;s,127.0.0.1:8095,127.0.0.1:9,g \$(grep -rlE /opt/caixinha2\|/opt/multimidia\|127.0.0.1:8095 . --include=*.py --include=*.qml --include=*.sh); chown -R som \$O'" || exit 1
P=9; [ -z "$LINK" ] || P=37795      # LINK=1: o Link da Casa, com o servico de mentira de tela_link.py; GERAR e FECHAR: onde tocar (x,y)
um "sh $C/testes/casa/servico.sh $P" || { echo "a copia ainda falaria com o servico de verdade: parei"; exit 1; }
L=; [ -z "$COR" ] || L=light.lampada_quarto_2
um "sed -i -E 's/property string luz(: .[a-z0-9_.]*.)?;/property string luz: \\\"$L\\\";/' $C/ct/opt/caixinha2/qml/casa/Cheia.qml"
um "runuser -u som -- env PASSOS=${LINK:+tela_link}${BARRA:+tela_barra}${COR:+tela_cor} GERAR=$GERAR FECHAR=$FECHAR CX_Y=${COR_Y:-0} bash $C/testes/casa/tela.sh"; r=$?
mkdir -p "$1" && um "tar cf - -C /tmp/casa-tela/fotos ." | tar xf - -C "$1"; exit $r
