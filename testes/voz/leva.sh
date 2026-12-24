#!/bin/sh
# Leva para /opt/cx2voz e prova contra uma copia do programa de voz. Nao mexe no microfone nem em nada instalado.
: "${PROXMOX:?diga o endereco do Proxmox}"; cd "$(dirname "$0")/../.." || exit 1; C=/opt/cx2voz
um() { ssh -o BatchMode=yes "root@$PROXMOX" "pct exec 113 -- $*"; }
tar czf - ct/opt/quiron ct/opt/multimidia/voz_local.py testes/voz | um "sh -c 'rm -rf $C; mkdir -p $C/lva; tar xzf - --no-same-owner -C $C; cd /opt/voz/lva && cp -r linux_voice_assistant tests sounds $C/lva; chmod -R a+rX $C'" || exit 1
um "runuser -u som -- env PYTHONUTF8=1 nice timeout 75 /opt/voz/lva/.venv/bin/python -B $C/testes/voz/prova.py $C $C/lva"
