#!/bin/sh
# Roda na caixinha como root: a prova com rede, processos e /tmp so dela. Nada do que ela abre sobra depois, e sobra de outra prova nao atrapalha.
# uso: isola.sh prova.py
C=/opt/cx2casa
[ -n "$DENTRO" ] || exec env DENTRO=1 unshare -nmpf --mount-proc --kill-child sh "$0" "$1"
ip link set lo up; mount -t tmpfs -o mode=1777 tmpfs /tmp && cp -a $C /tmp/c && mount --bind /tmp/c $C || exit 1
runuser -u som -- env -u DENTRO PYTHONUTF8=1 nice timeout 110 python3 -B "$C/testes/casa/$1" $C
