#!/bin/sh
# O bloqueio do SSH (caixinha-bt/ssh_pc.py) com um sshd de verdade, mas fechado num mundo a parte: rede, processos e pastas proprios.
# Nada de fora alcanca este sshd, e as chaves e ligacoes de verdade nao aparecem aqui dentro. Como root: sh testes/ssh_chave.sh
[ "$1" = dentro ] || exec unshare --net --pid --fork --mount --mount-proc --kill-child sh "$0" dentro "$(cd "$(dirname "$0")/.." && pwd)"
R=$2; H=$(getent passwd som | cut -d: -f6); set -e
mount --make-rprivate /
for d in "$H" /var/lib/multimidia /root /run; do mkdir -p "$d"; mount -t tmpfs -o mode=755 none "$d"; done
mkdir -p /run/sshd /var/lib/multimidia/pc; chown -R som "$H" /var/lib/multimidia; ip link set lo up
/usr/sbin/sshd -D -e 2>/run/sshd.txt & sleep .5
cd /; exec su som -s /bin/sh -c "PYTHONDONTWRITEBYTECODE=1 HOME=$H exec timeout 80 python3 -B $R/testes/ssh_chave.py"
