#!/bin/sh
# Depois de leva.sh: copia a interface para /opt/cx2integra/tela (com os compilados do ar) e prova numa tela virtual. Uma por vez. Fotos em $1
: "${PROXMOX:?diga o endereco do Proxmox}"; cd "$(dirname "$0")/../.." || exit 1; C=/opt/cx2integra
um() { ssh -o BatchMode=yes "root@$PROXMOX" "pct exec 113 -- $*"; }
um "sh -c 'for p in /proc/[0-9]*/environ; do tr \"\\0\" \"\\n\" < \$p 2>/dev/null | grep -qx WLR_BACKENDS=headless && exit 9; done; exit 0'" || { echo "outra tela virtual esta aberta: espere"; exit 9; }
tar czf - ct/opt/caixinha2 ct/opt/multimidia | um "sh -c 'rm -rf $C/tela $C/mm; mkdir -p $C/tela; tar xzf - --no-same-owner --strip-components=2 -C $C/tela; mv $C/tela/multimidia $C/mm; mv $C/tela/caixinha2/* $C/tela/; cp /opt/caixinha2/libtela.so $C/tela/; cp /opt/caixinha2/musica/*.so $C/tela/musica/; sed -i \"s,/opt/caixinha2,$C/tela,g;s,/opt/multimidia,$C/mm,g\" \$(grep -rlE \"/opt/caixinha2|/opt/multimidia\" $C/tela $C/mm --include=*.py --include=*.qml --include=*.sh) 2>/dev/null; true'" || exit 1
um "runuser -u som -- bash $C/testes/integracao/tela.sh"; r=$?
mkdir -p "$1" && um "tar cf - -C /tmp/cxint-tela/fotos ." | tar xf - -C "$1"; exit $r
