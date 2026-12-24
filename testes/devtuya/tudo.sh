#!/bin/bash
# Uma tela virtual por vez. uso: PROXMOX=... tudo.sh pasta-das-fotos ["passos.py 1280x720" ...]; sem rodadas: todas, em pe e deitada
A="$(cd "$(dirname "$0")" && pwd)"; F="$1"; shift; mkdir -p "$F"; unset REUSA
[ $# -gt 0 ] || for p in passos_unida passos_unida2 passos_unida3 passos_unida4 passos_portao passos_codigo passos_casa passos_casa2 passos_casa3; do set -- "$@" "$p 720x1280"; [ -n "$SO_EM_PE" ] || set -- "$@" "$p 1280x720"; done
for r; do
  read -r p t <<< "$r"; p="${p%.py}"; echo "== $p $t"
  for v in $(seq 12); do timeout 130 bash "$A/leva.sh" "$F/$t-$p" $p.py $t; e=$?; [ $e = 9 ] || break; sleep 15; done      # 9: outra tela virtual aberta; espera a vez
  [ $e = 0 ] || { echo "parou aqui: codigo $e"; exit $e; }; export REUSA=1; done
