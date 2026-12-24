#!/bin/sh
# Leva a Casa para /opt/cx2casa (copia propria) e prova sem tela, com motor de verdade e aparelhos de mentira. Nao mexe em nada instalado nem fala com o Home Assistant.
# uso: PROXMOX=... leva.sh [prova.py | aparelhos.py | pc_so_casa.py]
: "${PROXMOX:?diga o endereco do Proxmox}"; cd "$(dirname "$0")/../.." || exit 1; C=/opt/cx2casa
um() { ssh -o BatchMode=yes "root@$PROXMOX" "pct exec 113 -- $*"; }
A=testes/casa/antes_pc.py; trap "rm -f $A" EXIT; [ "$1" = pc_so_casa.py ] && git show c208305:ct/opt/caixinha-bt/pc.py > $A      # o pc.py de antes, para provar a volta de versao
tar czf - ct/opt/dispositivos ct/opt/quiron ct/opt/multimidia ct/opt/caixinha-bt ct/opt/caixinha2 testes/dispositivos testes/integracao testes/casa testes/devtuya | um "sh -c 'rm -rf $C; mkdir -p $C; tar xzf - --no-same-owner -C $C; sh $C/testes/casa/prepara.sh'" || exit 1
um "sh $C/testes/casa/isola.sh ${1:-prova.py}"
