#!/bin/bash
# Hookscript da caixinha multimidia: faz o rodizio de tela de sempre (tela-hook.sh) e, com ela ligada, entrega a placa
# Wi-Fi do servidor para ela. Enquanto a caixinha esta ligada a placa e so dela; ao desligar, volta sozinha ao servidor.
# Sem placa, ou se algo falhar, a caixinha liga do mesmo jeito.
#   pct set <id> --hookscript local:snippets/caixinha-hook.sh
D=$(dirname "$(readlink -f "$0")")
"$D/tela-hook.sh" "$@"; r=$?
if [ "$2" = post-start ]; then
  (
    pid=$(lxc-info -n "$1" -pH 2>/dev/null)
    for p in /sys/class/ieee80211/phy*; do
      [ -n "$pid" ] && [ -e "$p" ] || continue
      if iw phy "$(basename "$p")" set netns "$pid"; then echo "$(date '+%F %T') Wi-Fi $(basename "$p") -> CT $1"
      else echo "$(date '+%F %T') Wi-Fi $(basename "$p"): nao foi para o CT $1"; fi
    done
  ) >> /var/log/tela-hook.log 2>&1
fi
exit $r
