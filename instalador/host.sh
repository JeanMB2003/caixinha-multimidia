# host.sh - pecas da caixinha no host Proxmox: scripts, regras udev, servicos, mapa das estacoes.
# shellcheck shell=bash

H="$RAIZ/host"

# Ja existe outra caixinha neste host? O toque/USB do host (multimidia-input) atende UMA caixinha:
# ela continua com eles, e a nova fica so com o que nao conflita (tela virtual, som, Bluetooth).
outra_caixinha() {
  local atual=""
  [ -r /etc/caixinha/caixinha.conf ] && atual=$(sed -n 's/^CAIXINHA_CT=//p' /etc/caixinha/caixinha.conf)
  # host montado a mao (antes do instalador): a caixinha e a do padrao dos scripts, se existir
  [ -z "$atual" ] && pct config 106 2>/dev/null | grep -q '^tags:.*multimidia' && atual=106
  [ -n "$atual" ] && [ "$atual" != "$CT_ID" ] && pct config "$atual" >/dev/null 2>&1 && echo "$atual"
  return 0
}

# scripts e regras (tambem usado no --atualizar)
instala_host_scripts() {
  OUTRA=$(outra_caixinha)
  titulo "Host: scripts e regras"
  local f
  for f in estacao estacoes-sync estacoes-inject majors-dinamicos tela multimidia-input multimidia-tela-hotplug; do
    faz install -m 755 "$H/usr/local/bin/$f" "/usr/local/bin/$f"
  done
  faz install -m 755 -D "$H/var/lib/vz/snippets/tela-hook.sh" /var/lib/vz/snippets/tela-hook.sh
  for f in 50-usb-sem-autosuspend 60-uinput-containers 98-multimidia-tela 99-estacoes 99-multimidia-input; do
    faz install -m 644 "$H/etc/udev/rules.d/$f.rules" "/etc/udev/rules.d/$f.rules"
  done
  for f in estacoes multimidia-input multimidia-input-sync; do
    faz install -m 644 "$H/etc/systemd/system/$f.service" "/etc/systemd/system/$f.service"
  done
  if [ -n "$OUTRA" ]; then
    aviso "ja existe a caixinha $OUTRA neste host: o toque/USB do host continuam com ela (a $CT_ID fica sem USB do host)"
    USB_PORTAS=
  else
  # a .path vigia o "dono" do grupo desta caixinha
  sed "s#/run/estacoes/tela-nvidia/dono#/run/estacoes/$GRUPO/dono#; s#dono da tela-nvidia#dono da $GRUPO#" \
    "$H/etc/systemd/system/multimidia-input-dono.path" | grava /etc/systemd/system/multimidia-input-dono.path
  if [ "${GPU_TIPO:-}" = nvidia ]; then
    faz install -m 644 "$H/etc/systemd/system/nvidia-devices.service" /etc/systemd/system/nvidia-devices.service
  fi
  printf '# gravado pelo install.sh da caixinha\nCAIXINHA_CT=%s\nCAIXINHA_GRUPO=%s\n' "$CT_ID" "$GRUPO" \
    | grava /etc/caixinha/caixinha.conf
  fi
  faz udevadm control --reload
  faz systemctl daemon-reload
}

instala_host() {
  instala_host_scripts

  titulo "Host: mapa da tela, do som e do USB ($GRUPO)"
  [ -f /etc/estacoes.conf ] || printf '# Mapa das estacoes (install.sh da caixinha)\n# porta sem mapa: fica so no Proxmox\npadrao host\n' \
    | grava /etc/estacoes.conf
  local linhas="" p
  [ -n "${GPU_PCI:-}" ] && linhas+="dri pci-$GPU_PCI $GRUPO"$'\n'
  for p in ${USB_PORTAS:-}; do linhas+="input $p $GRUPO"$'\n'; done
  if [ -n "$linhas" ]; then
    if [ "$SIMULAR" = 1 ]; then echo "   [simular] /etc/estacoes.conf ganharia:"; printf '%s' "$linhas" | sed 's/^/      | /'
    else
      # tira mapas antigos das mesmas pecas e acrescenta os novos
      while read -r tipo chave _; do
        [ -n "$tipo" ] && sed -i "\#^$tipo $chave #d" /etc/estacoes.conf
      done <<< "$linhas"
      printf '%s' "$linhas" >> /etc/estacoes.conf
      msg "mapa gravado em /etc/estacoes.conf"
    fi
  fi

  titulo "Host: usuario e grupos do container"
  # o usuario som (2000) e os grupos video (44) e render do container sao os mesmos do host
  H_RENDER=$(getent group render | cut -d: -f3); H_RENDER=${H_RENDER:-993}
  local l
  for l in "/etc/subuid root:2000:1" "/etc/subgid root:44:1" "/etc/subgid root:$H_RENDER:1"; do
    set -- $l
    grep -qx "$2" "$1" 2>/dev/null || { [ "$SIMULAR" = 1 ] && echo "   [simular] $1 += $2" || echo "$2" >> "$1"; }
  done

  if [ "$BT" = sim ]; then
    titulo "Host: Bluetooth"
    command -v bluetoothctl >/dev/null || faz apt-get install -y bluez
    faz systemctl enable --now bluetooth
  fi

  titulo "Host: servicos"
  local servs="estacoes multimidia-input multimidia-input-dono.path"
  [ "${GPU_TIPO:-}" = nvidia ] && servs="nvidia-devices $servs"
  # shellcheck disable=SC2086
  faz systemctl enable $servs
  [ "${GPU_TIPO:-}" = nvidia ] && faz systemctl start nvidia-devices
  # sem restart: nao derruba o que outras estacoes/caixinhas ja estao usando
  faz systemctl start estacoes multimidia-input multimidia-input-dono.path
  faz /usr/local/bin/estacoes-sync
  [ -n "$OUTRA" ] || faz /usr/local/bin/multimidia-input sync
}

# ---------------------------------------------------------------- desinstalar
desinstala() {
  local id=$1
  pct config "$id" >/dev/null 2>&1 || morre "nao existe container $id"
  local nome; nome=$(pct config "$id" | awk -F': ' '/^hostname:/ {print $2}')
  pct config "$id" | grep -q '^tags:.*multimidia' || aviso "o container $id ($nome) nao tem a tag multimidia"
  local r; r=$(_w --title "Desinstalar" --inputbox "Isto APAGA o container $id ($nome) e o disco dele, sem volta.\nAs configuracoes e o estado da caixinha somem junto.\n\nPara confirmar, digite o ID: $id" 14 72 "") || morre "cancelado"
  [ "$r" = "$id" ] || morre "ID nao confere: nada foi apagado"
  titulo "Desinstalando a caixinha $id"
  faz pct stop "$id" || true
  faz pct destroy "$id" --purge 1
  [ -f /etc/caixinha/caixinha.conf ] && grep -qx "CAIXINHA_CT=$id" /etc/caixinha/caixinha.conf && {
    faz systemctl disable --now multimidia-input-dono.path multimidia-input || true
    faz rm -f /etc/udev/rules.d/98-multimidia-tela.rules /etc/udev/rules.d/99-multimidia-input.rules \
      /etc/systemd/system/multimidia-input-dono.path /etc/caixinha/caixinha.conf
    faz udevadm control --reload
  }
  faz rm -f "$RESPOSTAS_DIR/$id.conf"
  msg "caixinha $id removida. As pecas gerais (estacoes, tela-hook, /etc/estacoes.conf) ficaram, pois outros containers podem usar."
}
