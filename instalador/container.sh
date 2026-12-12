# container.sh - cria o LXC, escreve o .conf com tela/som/USB/Bluetooth e instala a caixinha dentro dele.
# shellcheck shell=bash

template_debian() {  # baixa o template Debian 13 se faltar; imprime storage:vztmpl/arquivo
  local t
  t=$(pveam list "$TEMPLATE_STORAGE" 2>/dev/null | awk '/debian-13-standard.*_amd64/ {print $1}' | sort | tail -1)
  if [ -z "$t" ]; then
    { faz pveam update
      local nome; nome=$(pveam available --section system | awk '/debian-13-standard.*_amd64/ {print $2}' | sort | tail -1)
      [ -n "$nome" ] || morre "nao achei o template debian-13-standard (pveam available)"
      msg "baixando o template $nome"
      faz pveam download "$TEMPLATE_STORAGE" "$nome"; } >&2   # so o nome do template vai para a saida
    t="$TEMPLATE_STORAGE:vztmpl/$nome"
  fi
  echo "$t"
}

cria_container() {
  titulo "Container $CT_ID"
  local tpl; tpl=$(template_debian)
  local net="name=eth0,bridge=$BRIDGE,ip=dhcp"; [ "$REDE" = fixo ] && net="name=eth0,bridge=$BRIDGE,ip=$IP,gw=$GW"
  local onb=0; [ "$ONBOOT" = sim ] && onb=1
  local tags="multimidia;$GRUPO;compartilha-tela"
  faz pct create "$CT_ID" "$tpl" --hostname "$HOSTN" --unprivileged 1 --features nesting=1 \
    --cores "$CORES" --memory "$RAM" --swap 512 --rootfs "$STORAGE:$DISCO" --net0 "$net" \
    --onboot "$onb" --ostype debian --tags "$tags" --hookscript local:snippets/tela-hook.sh \
    --description "Caixinha multimidia (install.sh)"

  # dispositivos (o gid e o do CONTAINER: audio 29, input 996)
  local n=0 d
  if [ "$SOM" != nenhum ]; then
    faz pct set "$CT_ID" --dev$n "/dev/snd/controlC$SOM,gid=29,mode=0660"; n=$((n+1))
    for d in /dev/snd/pcmC${SOM}D*p; do faz pct set "$CT_ID" --dev$n "$d,gid=29,mode=0660"; n=$((n+1)); done
  fi
  faz pct set "$CT_ID" --dev$n "/dev/uinput,gid=996,mode=0660"; n=$((n+1))
  faz pct set "$CT_ID" --dev$n "/dev/uhid,gid=996,mode=0660"; n=$((n+1))
  if [ "$GPU_TIPO" = nvidia ]; then
    for d in /dev/nvidia0 /dev/nvidiactl /dev/nvidia-modeset /dev/nvidia-uvm /dev/nvidia-uvm-tools; do
      [ -e "$d" ] || [ "$SIMULAR" = 1 ] || morre "falta $d no host (systemctl start nvidia-devices)"
      faz pct set "$CT_ID" --dev$n "$d,mode=0666"; n=$((n+1))
    done
  fi

  # linhas cruas do LXC: mapeamento de ids, montagens e permissoes
  local uvm; uvm=$(awk '$2=="nvidia-uvm" {print $1}' /proc/devices)
  H_RENDER=${H_RENDER:-$(getent group render | cut -d: -f3)}; H_RENDER=${H_RENDER:-993}
  {
    echo "lxc.idmap: u 0 100000 2000"
    echo "lxc.idmap: u 2000 2000 1"
    echo "lxc.idmap: u 2001 102001 63535"
    echo "lxc.idmap: g 0 100000 44"
    echo "lxc.idmap: g 44 44 1"
    echo "lxc.idmap: g 45 100045 947"
    echo "lxc.idmap: g 992 $H_RENDER 1"
    echo "lxc.idmap: g 993 100993 64543"
    echo "lxc.mount.entry: /run/udev mnt/hostudev none bind,ro,optional,create=dir 0 0"
    echo "lxc.mount.entry: /run/multimidia/input dev/input none bind,optional,create=dir 0 0"
    echo "lxc.cgroup2.devices.allow: c 13:* rwm"
    if [ "$GPU" != nenhuma ]; then
      echo "lxc.cgroup2.devices.allow: c 226:* rwm"
      echo "lxc.cgroup2.devices.allow: c 89:* rwm"
      echo "lxc.mount.entry: /run/estacoes/$GRUPO/dri dev/dri none bind,optional,create=dir 0 0"
    fi
    echo "lxc.mount.entry: /run/estacoes/$GRUPO mnt/estacao none bind,ro,optional,create=dir 0 0"
    [ "$GPU_TIPO" = nvidia ] && [ -n "$uvm" ] && echo "lxc.cgroup2.devices.allow: c $uvm:* rwm"
    if [ "$BT" = sim ]; then
      echo "lxc.apparmor.raw: dbus,"
      echo "lxc.mount.entry: /run/dbus mnt/dbus-host none bind,create=dir 0 0"
    fi
  } > /tmp/caixinha-lxc-$CT_ID.txt
  if [ "$SIMULAR" = 1 ]; then echo "   [simular] /etc/pve/lxc/$CT_ID.conf ganharia:"; sed 's/^/      | /' /tmp/caixinha-lxc-$CT_ID.txt
  else cat /tmp/caixinha-lxc-$CT_ID.txt >> "/etc/pve/lxc/$CT_ID.conf"; fi
  rm -f /tmp/caixinha-lxc-$CT_ID.txt
  salva_respostas
}

# pacote com os arquivos da caixinha (ct/) + o script de dentro, enviado ao container
_empacota() {
  local pac=/tmp/caixinha-ct-$CT_ID.tar.gz
  tar czf "$pac" --owner=0 --group=0 -C "$RAIZ" ct instalador/dentro-do-ct.sh
  echo "$pac"
}
_variaveis_ct() {  # respostas que o script de dentro precisa
  echo "CT_ID=$CT_ID GPU_TIPO=$GPU_TIPO SAIDA=$SAIDA ORIENTACAO=$ORIENTACAO SOM=$SOM BT=$BT" \
       "NVIDIA_VERSAO=${NVIDIA_VERSAO:-} OPCIONAIS='$OPCIONAIS' TZ_HOST=$(cat /etc/timezone 2>/dev/null || echo America/Sao_Paulo)"
}

instala_no_container() {
  titulo "Instalando dentro do container (demora: pacotes e downloads)"
  faz pct start "$CT_ID"
  if [ "$SIMULAR" = 1 ]; then
    echo "   [simular] enviaria ct/ + instalador/dentro-do-ct.sh e rodaria: $(_variaveis_ct) dentro-do-ct.sh instalar"
    return 0
  fi
  local i; for i in $(seq 1 30); do pct exec "$CT_ID" -- true 2>/dev/null && break; sleep 1; done
  local pac; pac=$(_empacota)
  pct push "$CT_ID" "$pac" /root/caixinha.tar.gz
  rm -f "$pac"
  # mostra o progresso na tela e guarda no log
  if ! pct exec "$CT_ID" -- bash -c "mkdir -p /root/caixinha && tar xzf /root/caixinha.tar.gz --no-same-owner -C /root/caixinha && \
    env $(_variaveis_ct) bash /root/caixinha/instalador/dentro-do-ct.sh instalar" 2>&1 | tee -a "$LOG"; then
    morre "a instalacao dentro do container falhou (veja $LOG)"
  fi
  msg "reiniciando o container"
  pct reboot "$CT_ID" >> "$LOG" 2>&1 || { pct stop "$CT_ID"; pct start "$CT_ID"; }
}

atualiza_container() {
  titulo "Atualizando a caixinha $CT_ID"
  pct status "$CT_ID" | grep -q running || faz pct start "$CT_ID"
  if [ "$SIMULAR" = 1 ]; then echo "   [simular] recopiaria /opt/multimidia, /opt/caixinha-bt e /usr/local/{bin,sbin}"; return 0; fi
  local pac; pac=$(_empacota)
  pct push "$CT_ID" "$pac" /root/caixinha.tar.gz; rm -f "$pac"
  if ! pct exec "$CT_ID" -- bash -c "rm -rf /root/caixinha && mkdir -p /root/caixinha && tar xzf /root/caixinha.tar.gz --no-same-owner -C /root/caixinha && \
    env $(_variaveis_ct) bash /root/caixinha/instalador/dentro-do-ct.sh atualizar" 2>&1 | tee -a "$LOG"; then
    morre "a atualizacao falhou (veja $LOG)"
  fi
  msg "atualizada; a interface reiniciou"
}

final() {
  [ "$SIMULAR" = 1 ] && { titulo "Fim da simulacao"; echo "Nada foi mudado. Rode sem --simular para instalar."; return; }
  local ip_ct="" i
  for i in $(seq 1 40); do
    ip_ct=$(pct exec "$CT_ID" -- sh -c "ip -4 -o addr show eth0 | awk '{print \$4}' | cut -d/ -f1" 2>/dev/null || true)
    [ -n "$ip_ct" ] && break; sleep 2
  done
  sleep 15
  local ui="nao conferido"
  if pct exec "$CT_ID" -- pgrep -f /opt/multimidia/multimidia.py >/dev/null 2>&1; then ui="rodando"; fi
  if pct exec "$CT_ID" -- grep -q Traceback /var/log/multimidia/ui.log 2>/dev/null; then ui="$ui (com erro no log: /var/log/multimidia/ui.log)"; fi
  titulo "Pronto"
  cat <<EOF
Caixinha $CT_ID instalada. IP: ${ip_ct:-?}   Interface: $ui

Proximos passos, na propria caixinha (app Conexoes):
  - Home Assistant: endereco e token de longa duracao
  - MQTT: servidor, usuario e senha
  - Frigate: endereco (cameras e alertas)
  - Proxmox: token de API (app Sistema)
EOF
  tem sunshine && echo "  - Sunshine: crie o usuario em https://${ip_ct:-<ip>}:47990 e pareie o Moonlight"
  tem lanmouse && echo "  - Lan Mouse: IP do PC e autorize o fingerprint (instale o Lan Mouse no PC tambem)"
  tem ytmusic && echo "  - YouTube Music: na primeira busca ele pede para autorizar a caixinha (aceite na tela)"
  cat <<EOF

Extensao do Chrome "Tocar na Caixinha": pasta extensao-caixinha (veja docs/extensao-chrome.md).
Atualizar depois:   ./install.sh --atualizar $CT_ID
Log da instalacao:  $LOG
EOF
}
