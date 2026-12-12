#!/bin/bash
# Hookscript do Proxmox: rodizio de tela por GRUPO.
# Cada tag que comeca com "tela" e um grupo independente (ex.: tela-vega, tela-nvidia).
# Antes de um container ligar (pre-start), desliga os outros containers que tenham
# alguma tag de grupo em comum com ele. Containers de grupos diferentes podem ficar
# ligados ao mesmo tempo (ex.: um na Vega e um na NVIDIA, cada um no seu HDMI).
# Vale para qualquer forma de ligar: painel web, pct start, onboot, comando tela.
# Instalar num container:  pct set <id> --hookscript local:snippets/tela-hook.sh
#
# Tag "compartilha-tela": o container NAO e desligado quando outro do grupo liga.
#   Ele so SOLTA a tela (a sessao dele vai para uma tela virtual) e a RETOMA quando
#   o outro desliga. Ex.: a caixinha multimidia (som/BT da casa nao podem parar).
#   - Quem e o dono da tela fica em /run/estacoes/<grupo>/dono (o CT ve em /mnt/estacao/dono);
#     tela livre = arquivo vazio (nunca e apagado, para quem vigia o arquivo ver a troca).
#   - O hook chama dentro do CT:  /usr/local/sbin/tela-evento soltar|retomar
#   - Um container com compartilha-tela, ao ligar, nunca derruba ninguem: se ja ha
#     dono, a sessao dele sobe direto na tela virtual.
vmid="$1"; phase="$2"
LOG=/var/log/tela-hook.log
BASE=/run/estacoes

tags() { pct config "$1" 2>/dev/null | awk -F': ' '/^tags:/ {print $2}' | tr ';, ' '\n\n\n'; }
grupos() { tags "$1" | grep -E '^tela' || true; }   # tags tela*, uma por linha
compartilha() { tags "$1" | grep -qx 'compartilha-tela'; }
rodando() { pct list | awk 'NR>1 && $2=="running" {print $1}'; }
log() { echo "$(date '+%F %T') $*" >> $LOG; }
evento() {  # $1=id $2=soltar|retomar (espera a sessao do CT reagir, no maximo 40 s)
  log "[$3] CT $1: $2 a tela"
  timeout 40 pct exec "$1" -- sh -c "[ -x /usr/local/sbin/tela-evento ] && exec /usr/local/sbin/tela-evento $2" >> $LOG 2>&1 || log "CT $1: tela-evento $2 falhou"
}

meus=$(grupos "$vmid" | sort -u)
[ -n "$meus" ] || exit 0

case "$phase" in
  pre-start)
    if compartilha "$vmid"; then
      # dono "fantasma" (CT que ja nao roda) nao conta
      for g in $meus; do
        d=$(cat $BASE/$g/dono 2>/dev/null)
        [ -n "$d" ] && ! rodando | grep -qx "$d" && : > $BASE/$g/dono && log "[$g] dono $d nao roda mais: tela livre"
      done
      exit 0
    fi
    for g in $meus; do mkdir -p $BASE/$g; echo "$vmid" > $BASE/$g/dono; done
    for id in $(rodando); do
      [ "$id" = "$vmid" ] && continue
      comum=$(comm -12 <(echo "$meus") <(grupos "$id" | sort -u) | head -1)
      [ -n "$comum" ] || continue
      if compartilha "$id"; then
        evento "$id" soltar "$comum"
      else
        log "[$comum] $vmid vai ligar -> desligando $id"
        pct shutdown "$id" --timeout 30 >/dev/null 2>&1 || pct stop "$id" >/dev/null 2>&1
      fi
    done
    ;;
  post-stop)
    compartilha "$vmid" && exit 0
    for g in $meus; do
      [ "$(cat $BASE/$g/dono 2>/dev/null)" = "$vmid" ] || continue
      : > $BASE/$g/dono
      for id in $(rodando); do
        grupos "$id" | grep -qx "$g" && compartilha "$id" && evento "$id" retomar "$g"
      done
    done
    ;;
esac
exit 0
