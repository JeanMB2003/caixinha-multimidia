#!/bin/bash
# Prova os aparelhos dentro da Casa no modo teste da caixinha: copia propria em /opt/cx2tuya, tela virtual, aparelhos e conta de mentira. Nada instalado e tocado.
# ARVORE=$(git write-tree) prova o que ainda nao foi gravado
# uso: PROXMOX=... leva.sh pasta-das-fotos [passos_unida.py] [1280x720 para deitada]
: "${PROXMOX:?diga o endereco do Proxmox}"; A="$(cd "$(dirname "$0")" && pwd)"; P="${2:-passos_unida.py}"; R="$A/../.."; mkdir -p "$1"; F="$(cd "$1" && pwd)"
um() { ssh -o BatchMode=yes "root@$PROXMOX" "pct exec 113 -- $*"; }
um "sh -c 'for p in /proc/[0-9]*/environ; do tr \"\\0\" \"\\n\" < \$p 2>/dev/null | grep -qx WLR_BACKENDS=headless && exit 9; done; exit 0'" || { echo "outra tela virtual esta aberta: espere"; exit 9; }
if [ -z "$REUSA" ]; then   # REUSA=1: a copia de la ja esta em dia
git -C "$R" archive "${ARVORE:-HEAD}" ct/opt/caixinha2 ct/opt/multimidia ct/opt/dispositivos testes/dispositivos testes/devtuya | um "sh -c 'rm -rf /opt/cx2tuya; mkdir -p /opt/cx2tuya; tar xf - --no-same-owner -C /opt/cx2tuya; bash /opt/cx2tuya/testes/devtuya/prepara.sh'" || exit 1
fi
um "runuser -u som -- bash /opt/cx2tuya/testes/devtuya/tela.sh $P ${3:-720x1280}"; r=$?
um "tar cf - -C /tmp/cxtuya/fotos ." | tar xf - -C "$F"; exit $r
