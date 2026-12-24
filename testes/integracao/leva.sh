#!/bin/sh
# Leva a integracao para /opt/cx2integra (copia propria) e roda as provas sem tela, juntas. Nao mexe em nada instalado.
: "${PROXMOX:?diga o endereco do Proxmox}"; cd "$(dirname "$0")/../.." || exit 1; C=/opt/cx2integra
um() { ssh -o BatchMode=yes "root@$PROXMOX" "pct exec 113 -- $*"; }
tar czf - ct/opt/alexa skill-alexa testes/alexa ct/opt/quiron ct/opt/dispositivos testes/quiron testes/dispositivos testes/integracao | um "sh -c 'rm -rf $C; mkdir -p $C; tar xzf - --no-same-owner -C $C; sh $C/testes/integracao/prepara.sh'" || exit 1
R="runuser -u som -- env PYTHONUTF8=1 nice timeout 85 python3 -B"; t=$(mktemp -d)
um "$R $C/testes/alexa/prova.py" > "$t/alexa" 2>&1 &
um "$R $C/testes/quiron/ponta_a_ponta.py" > "$t/quiron" 2>&1 & um "$R $C/motor/troca_prova.py" > "$t/motor" 2>&1 &
um "$R $C/testes/integracao/motor_quiron.py $C/motor2 17700" > "$t/juntos" 2>&1 &
um "$R $C/testes/integracao/camera_quiron.py $C/motor3 18700" > "$t/camera" 2>&1 & wait      # motor2: portas de mentira proprias, para rodar ao mesmo tempo
for x in quiron alexa motor juntos camera; do echo "== $x"; cat "$t/$x"; done; rm -rf "$t"
