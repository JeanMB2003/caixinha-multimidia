#!/bin/bash
# Prova paginas da central numa copia (/opt/cx2central), com tela virtual e dados de mentira. uso: PROXMOX=... leva.sh pasta-das-fotos papel.py [1280x720]
: "${PROXMOX:?diga o endereco do Proxmox}"; R="$(cd "$(dirname "$0")/../.." && pwd)"; mkdir -p "$1"; F="$(cd "$1" && pwd)"; C=/opt/cx2central
um() { ssh -o BatchMode=yes "root@$PROXMOX" "pct exec 113 -- $*"; }
um "sh -c 'for p in /proc/[0-9]*/environ; do tr \"\\0\" \"\\n\" < \$p 2>/dev/null | grep -qx WLR_BACKENDS=headless && exit 9; done; exit 0'" || { echo "outra tela virtual esta aberta: espere"; exit 9; }
T=$(mktemp -d); (cd "$R" && tar cf - ct/opt/caixinha2 ct/opt/multimidia ct/opt/dispositivos testes/dispositivos testes/devtuya testes/central) | tar xf - -C "$T"
for p in "$T"/testes/central/*.py; do grep -qE '^APP|^exec' "$p" || printf '\nAPP = "casa"      # so para saber que a tela abriu\nMARCA = lambda x: x.property("solta") is True and x.property("mg") is not None\n' >> "$p"; done
cp "$T"/testes/central/*.py "$T/testes/devtuya/"; sed -i "s,cx2tuya,cx2central,g;s,tktuya,tkcentral,g;s,cxtuya,cxcentral,g" "$T"/testes/devtuya/*.sh
tar cf - -C "$T" . | um "sh -c 'rm -rf $C; mkdir -p $C; tar xf - --no-same-owner -C $C; [ -d $C/ct/opt/multimidia/papeis ] || cp -r /opt/multimidia/papeis $C/ct/opt/multimidia/; bash $C/testes/devtuya/prepara.sh'"; rm -rf "$T"
um "systemd-run --scope -q -p MemoryMax=1500M -p MemorySwapMax=0 -p CPUQuota=200% runuser -u som -- bash $C/testes/devtuya/tela.sh $2 ${3:-720x1280}"
um "tar cf - -C /tmp/cxcentral/fotos ." | tar xf - -C "$F"; um "rm -rf $C /tmp/cxcentral"
