# perguntas.sh - as perguntas da instalacao. Qualquer variavel ja definida no ambiente pula a pergunta:
#   CT_ID HOSTN STORAGE DISCO RAM CORES BRIDGE REDE(dhcp|fixo) IP(ex. 192.168.0.50/24) GW ONBOOT(sim|nao)
#   GPU(<pci>|nenhuma) SAIDA(hdmi|virtual) ORIENTACAO(retrato|paisagem)
#   SOM(<numero da placa>|nenhum) BT(sim|nao) USB(sim|nao) USB_PORTAS("<porta> <porta>")
#   OPCIONAIS("sunshine lanmouse ytmusic chromium")  CONFIRMA=sim
# shellcheck shell=bash

pergunta_tudo() {
  pergunta_container
  pergunta_video
  pergunta_som
  pergunta_bt
  pergunta_usb
  pergunta_opcionais
}

# ---------------------------------------------------------------- 1. container
pergunta_container() {
  local livre; livre=$(pvesh get /cluster/nextid 2>/dev/null || echo 120)
  pergunta_texto CT_ID "Container" "ID do container da caixinha:" "$livre"
  [[ "$CT_ID" =~ ^[0-9]+$ ]] || morre "ID invalido: $CT_ID"
  pct status "$CT_ID" >/dev/null 2>&1 && morre "ja existe um container $CT_ID (use outro ID, ou --atualizar $CT_ID)"
  pergunta_texto HOSTN "Container" "Nome do container:" "caixinha-multimidia"

  # storage para o disco (rootdir) e para o template (vztmpl)
  local itens=() s tipo livre_gb
  while read -r s tipo _ _ _ livre_kb _; do
    livre_gb=$(( ${livre_kb:-0} / 1024 / 1024 ))
    itens+=("$s" "$tipo, ${livre_gb} GB livres")
  done < <(pvesm status --content rootdir 2>/dev/null | awk 'NR>1 && $3=="active"')
  [ ${#itens[@]} -gt 0 ] || morre "nenhum storage ativo aceita containers (rootdir)"
  pergunta_menu STORAGE "Disco" "Onde fica o disco do container?" "${itens[@]}"
  # template no "local" se ele aceitar; senao no primeiro storage que guarda templates
  TEMPLATE_STORAGE=${TEMPLATE_STORAGE:-$(pvesm status --content vztmpl 2>/dev/null | awk 'NR>1 && $3=="active" {print $1}' | grep -x local || \
    pvesm status --content vztmpl 2>/dev/null | awk 'NR>1 && $3=="active" {print $1; exit}')}
  [ -n "$TEMPLATE_STORAGE" ] || morre "nenhum storage ativo guarda templates (vztmpl); habilite 'Container template' no 'local'"

  pergunta_texto DISCO "Disco" "Tamanho do disco em GB (a caixinha usa uns 8 GB; sobra para apps da Loja):" "16"
  pergunta_texto RAM "Memoria" "Memoria RAM em MB:" "3072"
  pergunta_texto CORES "Processador" "Numero de nucleos:" "4"
  for v in DISCO RAM CORES; do [[ "${!v}" =~ ^[0-9]+$ ]] || morre "$v invalido: ${!v}"; done

  itens=(); for s in $(ls /sys/class/net | grep -E '^vmbr'); do itens+=("$s" "bridge $(cat /sys/class/net/$s/address 2>/dev/null)"); done
  [ ${#itens[@]} -gt 0 ] || morre "nenhuma bridge vmbr* encontrada"
  if [ ${#itens[@]} -eq 2 ]; then BRIDGE=${BRIDGE:-${itens[0]}}; fi
  pergunta_menu BRIDGE "Rede" "Bridge de rede:" "${itens[@]}"
  pergunta_menu REDE "Rede" "Endereco IP da caixinha:" dhcp "Automatico (DHCP do roteador)" fixo "Fixo (recomendado: a extensao e o PC acham sempre no mesmo lugar)"
  if [ "$REDE" = fixo ]; then
    pergunta_texto IP "Rede" "IP com mascara (ex.: 192.168.0.50/24):" ""
    [[ "$IP" =~ ^[0-9.]+/[0-9]+$ ]] || morre "IP invalido: $IP"
    local gw_padrao; gw_padrao=$(ip route | awk '/^default/ {print $3; exit}')
    pergunta_texto GW "Rede" "Gateway (roteador):" "$gw_padrao"
  fi
  pergunta_sim ONBOOT "Container" "Ligar a caixinha junto com o Proxmox?" sim
}

# ---------------------------------------------------------------- 2. video
pergunta_video() {
  local itens=() pci desc vend
  while read -r pci desc; do
    vend=$(cat /sys/bus/pci/devices/$pci/vendor 2>/dev/null)
    case $vend in 0x10de) desc="NVIDIA: $desc" ;; 0x8086) desc="Intel: $desc" ;; 0x1002) desc="AMD: $desc" ;; esac
    itens+=("$pci" "${desc:0:60}")
  done < <(lspci -D | awk '/VGA compatible|3D controller|Display controller/ {p=$1; $1=""; sub(/^ [^:]*: /,""); print p, $0}')
  itens+=(nenhuma "Sem placa de video: so tela virtual (vista pelo Moonlight)")
  pergunta_menu GPU "Video" "Qual placa de video a caixinha usa?\n(A placa fica para a caixinha; o Proxmox nao deve usar a mesma saida.)" "${itens[@]}"

  if [ "$GPU" = nenhuma ]; then
    GPU_TIPO=nenhuma; GPU_PCI=; SAIDA=virtual
  else
    GPU_PCI=$GPU
    [ -d "/sys/bus/pci/devices/$GPU_PCI" ] || morre "placa $GPU_PCI nao encontrada"
    case $(cat /sys/bus/pci/devices/$GPU_PCI/vendor) in
      0x10de) GPU_TIPO=nvidia ;; 0x8086) GPU_TIPO=intel ;; 0x1002) GPU_TIPO=amd ;; *) GPU_TIPO=outra ;;
    esac
    if [ "$GPU_TIPO" = nvidia ]; then
      command -v nvidia-smi >/dev/null || morre "a placa e NVIDIA, mas o driver nao esta instalado no host.
Instale o driver NVIDIA no Proxmox (com nvidia-drm modeset=1) e rode o instalador de novo."
      NVIDIA_VERSAO=$(nvidia-smi --query-gpu=driver_version --format=csv,noheader | head -1)
      [ "$(cat /sys/module/nvidia_drm/parameters/modeset 2>/dev/null)" = Y ] || \
        aviso "nvidia-drm sem modeset=1: o HDMI nao vai funcionar ate: echo 'options nvidia-drm modeset=1' > /etc/modprobe.d/nvidia-drm.conf e reiniciar"
    fi
    pergunta_menu SAIDA "Video" "Como a caixinha usa essa placa?" \
      hdmi "Tela de verdade: desenha no HDMI/DP da placa (e no Moonlight)" \
      virtual "So tela virtual (Moonlight); a placa so acelera o video"
  fi
  pergunta_menu ORIENTACAO "Tela" "Orientacao da tela:" retrato "Em pe (720x1280) - telinha touch" paisagem "Deitada (1280x720)"

  # grupo de tela: o mesmo que a placa ja tiver em /etc/estacoes.conf, senao um novo
  if [ -z "${GRUPO:-}" ]; then
    GRUPO=$( [ -n "$GPU_PCI" ] && awk -v p="pci-$GPU_PCI" '$1=="dri" && $2==p {print $3}' /etc/estacoes.conf 2>/dev/null | head -1 || true )
    GRUPO=${GRUPO:-tela-caixinha}
  fi
}

# ---------------------------------------------------------------- 3. som
pergunta_som() {
  pergunta_sim TEM_SOM "Som" "A caixinha vai ter saida de som?" sim
  if [ "$TEM_SOM" = nao ]; then SOM=nenhum; SOM_NOME=; return; fi
  local itens=() n nome onde
  while read -r n nome; do
    onde=$(readlink -f /sys/class/sound/card$n/device 2>/dev/null)
    case $onde in *usb*) onde="USB" ;; *) onde="PCI $(basename "$(dirname "$onde")" 2>/dev/null)" ;; esac
    itens+=("$n" "${nome:0:44} ($onde)")
  done < <(sed -n 's/^ *\([0-9]\+\) \[[^]]*\]: *[^-]*- *\(.*\)$/\1 \2/p' /proc/asound/cards)
  [ ${#itens[@]} -gt 0 ] || { aviso "nenhuma placa de som no host: seguindo sem som"; SOM=nenhum; return; }
  pergunta_menu SOM "Som" "Qual placa toca o som da caixinha?\n(HDMI da placa de video, placa USB ou a da placa-mae)" "${itens[@]}"
  SOM_NOME=$(sed -n "s/^ *$SOM \[[^]]*\]: *[^-]*- *\(.*\)$/\1/p" /proc/asound/cards)
  ls /dev/snd/pcmC${SOM}D*p >/dev/null 2>&1 || morre "a placa $SOM nao tem saida de som (pcmC${SOM}D*p)"
  case $(readlink -f /sys/class/sound/card$SOM/device) in *usb*)
    aviso "placa USB: o numero dela ($SOM) pode mudar se outra placa USB entrar antes. Depois, --atualizar $CT_ID acerta." ;;
  esac
}

# ---------------------------------------------------------------- 4. bluetooth
pergunta_bt() {
  local hcis; hcis=$(ls /sys/class/bluetooth 2>/dev/null | grep -E '^hci[0-9]+$' || true)
  if [ -z "$hcis" ]; then
    BT=${BT:-nao}; [ "$BT" = sim ] && aviso "nenhum adaptador Bluetooth no host agora; o Bluetooth fica ligado e funciona quando ele aparecer"
    return
  fi
  local nomes=""; for h in $hcis; do nomes+="  $h: $(cat /sys/class/bluetooth/$h/device/../product 2>/dev/null || echo adaptador)\n"; done
  pergunta_sim BT "Bluetooth" "A caixinha vai usar Bluetooth (celular tocando musica nela)?\n\nAdaptadores no host:\n$nomes\nA caixinha usa o Bluetooth do proprio host (bluetoothd do Proxmox)." sim
}

# ---------------------------------------------------------------- 5. USB (toque, teclado, controle)
lista_portas_usb() {  # porta|nome  (uma por porta fisica; so dispositivos de entrada)
  local ev p nome
  for ev in /dev/input/event*; do
    p=$(udevadm info -q property -n "$ev" 2>/dev/null | sed -n 's/^ID_PATH=//p' | sed -E 's/:[0-9]+\.[0-9]+$//')
    case "$p" in *usb*) ;; *) continue ;; esac
    nome=$(cat /sys/class/input/$(basename "$ev")/device/name 2>/dev/null)
    echo "$p|$nome"
  done | sort -u -t'|' -k1,1
}
pergunta_usb() {
  if [ -n "$(outra_caixinha)" ]; then
    aviso "a caixinha $(outra_caixinha) ja usa o toque/USB deste host: esta fica sem USB"; USB=nao; USB_PORTAS=; return
  fi
  pergunta_sim USB "USB" "Vai passar algum aparelho USB para a caixinha?\n(tela touch, teclado, mouse, controle...)" sim
  if [ "$USB" = nao ]; then USB_PORTAS=; return; fi
  local itens=() p nome
  while IFS='|' read -r p nome; do
    [ -n "$p" ] || continue
    itens+=("$p" "${nome:0:40}" OFF)
  done < <(lista_portas_usb)
  [ ${#itens[@]} -gt 0 ] || { aviso "nenhum aparelho de entrada USB ligado agora"; USB_PORTAS=; return; }
  pergunta_lista USB_PORTAS "USB" "Marque (espaco) o que vai para a caixinha. Vale a PORTA: outro aparelho\nna mesma porta tambem vai." "${itens[@]}"
}

# ---------------------------------------------------------------- 6. opcionais
pergunta_opcionais() {
  local hdmi_on=ON; [ "$SAIDA" = virtual ] && hdmi_on=ON
  pergunta_lista OPCIONAIS "Opcionais" "O que mais instalar?" \
    sunshine "Sunshine: ver e usar a caixinha pelo Moonlight" $hdmi_on \
    lanmouse "Lan Mouse: mouse e teclado do PC passam para a caixinha" OFF \
    ytmusic  "YouTube Music (app + API para a busca e a extensao)" ON \
    chromium "Chromium e a Loja (Flathub)" ON
  [ "$SAIDA" = virtual ] && ! tem sunshine && aviso "tela virtual sem Sunshine: a caixinha nao vai aparecer em lugar nenhum"
  return 0
}

# ---------------------------------------------------------------- resumo
mostra_resumo() {
  local rede="DHCP"; [ "$REDE" = fixo ] && rede="$IP (gateway $GW)"
  local video="nenhuma (tela virtual)"; [ "$GPU" != nenhuma ] && video="$GPU_TIPO $GPU_PCI, saida $SAIDA"
  [ "$GPU_TIPO" = nvidia ] && video+=", driver $NVIDIA_VERSAO"
  RESUMO="Container $CT_ID ($HOSTN)
  disco ${DISCO} GB em $STORAGE, ${RAM} MB, $CORES nucleos, $BRIDGE, $rede, liga com o Proxmox: $ONBOOT
Video: $video, tela $ORIENTACAO, grupo $GRUPO
Som: $( [ "$SOM" = nenhum ] && echo nenhum || echo "placa $SOM - $SOM_NOME" )
Bluetooth: $BT
USB: ${USB_PORTAS:-nenhum}
Opcionais: ${OPCIONAIS:-nenhum} + papeis de parede

Depois, HA, MQTT, Frigate, Proxmox, Sunshine e Lan Mouse se configuram
na propria caixinha, no app Conexoes."
  titulo "Resumo"; echo "$RESUMO"
}
confirma_ou_sai() {
  [ "$SIMULAR" = 1 ] && { msg "modo simular: nada sera mudado; o que seria feito:"; return 0; }
  [ "${CONFIRMA:-}" = sim ] && return 0
  _w --title "Confirmar" --yes-button "Instalar" --no-button "Cancelar" --yesno "$RESUMO" 22 78 || morre "instalacao cancelada"
}
