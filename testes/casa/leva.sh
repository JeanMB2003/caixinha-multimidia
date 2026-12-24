#!/bin/sh
# Leva a Casa para /opt/cx2casa (copia propria) e prova sem tela, com motor de verdade e aparelhos de mentira. Nao mexe em nada instalado nem fala com o Home Assistant.
: "${PROXMOX:?diga o endereco do Proxmox}"; cd "$(dirname "$0")/../.." || exit 1; C=/opt/cx2casa
um() { ssh -o BatchMode=yes "root@$PROXMOX" "pct exec 113 -- $*"; }
tar czf - ct/opt/dispositivos ct/opt/quiron ct/opt/multimidia ct/opt/caixinha-bt ct/opt/caixinha2 testes/dispositivos testes/integracao testes/casa | um "sh -c 'rm -rf $C; mkdir -p $C; tar xzf - --no-same-owner -C $C; sh $C/testes/casa/prepara.sh'" || exit 1
um "runuser -u som -- env PYTHONUTF8=1 nice timeout 80 python3 -B $C/testes/casa/prova.py $C"
