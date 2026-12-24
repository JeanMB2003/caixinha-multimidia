#!/bin/bash
# As sete rodadas, uma tela virtual por vez. uso: PROXMOX=... tudo.sh pasta-das-fotos
A="$(cd "$(dirname "$0")" && pwd)"; mkdir -p "$1"; unset REUSA
for r in "passos 1280x720" "passos2 1280x720" "passos3 1280x720" "passos4 720x1280" ${SO_DEITADA:+fim} "passos 720x1280" "passos2 720x1280" "passos3 720x1280"; do
  [ "$r" = fim ] && break; set -- "$1" $r; echo "== $2 $3"; timeout 130 bash "$A/leva.sh" "$1/$3-$2" $2.py $3; export REUSA=1; done
