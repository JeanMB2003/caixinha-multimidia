#!/usr/bin/env bash
# dentro-do-ct.sh instalar|atualizar - roda DENTRO do container (enviado pelo install.sh do host).
# Recebe as respostas por variaveis: CT_ID GPU_TIPO SAIDA ORIENTACAO SOM BT NVIDIA_VERSAO OPCIONAIS TZ_HOST
set -Eeuo pipefail
MODO=${1:-instalar}
SRC=/root/caixinha/ct
export DEBIAN_FRONTEND=noninteractive
passo() { echo; echo "[caixinha] $*"; }
trap 'echo "[caixinha] ERRO na linha $LINENO: $BASH_COMMAND" >&2' ERR
tem() { case " ${OPCIONAIS:-} " in *" $1 "*) return 0 ;; esac; return 1; }

copia_programa() {  # o que o --atualizar tambem troca: programa e scripts (configs e estado ficam)
  passo "copiando o programa da caixinha"
  mkdir -p /opt/multimidia /opt/caixinha-bt /etc/multimidia
  cp -a "$SRC/opt/multimidia/." /opt/multimidia/
  cp -a "$SRC/opt/caixinha-bt/." /opt/caixinha-bt/
  cp -a "$SRC/usr/local/bin/." /usr/local/bin/
  cp -a "$SRC/usr/local/sbin/." /usr/local/sbin/
  chmod 755 /usr/local/bin/* /usr/local/sbin/* /opt/multimidia/multimidia-ui
  find /opt/multimidia -name __pycache__ -prune -exec rm -rf {} +
  printf '# gravado pelo instalador\nCAIXINHA_CT=%s\n' "$CT_ID" > /etc/multimidia/caixinha.conf
}

if [ "$MODO" = atualizar ]; then
  copia_programa
  systemctl restart caixinha-bt || true
  pkill -9 -f '^/usr/bin/python3 /opt/multimidia/multimidia[.]py' || true   # o multimidia-ui religa em ~1 s
  rm -rf /root/caixinha /root/caixinha.tar.gz
  exit 0
fi

# ================================================================ instalar
passo "esperando a rede"
for i in $(seq 1 30); do getent hosts deb.debian.org >/dev/null && break; sleep 2; done

passo "fuso e idioma"
ln -sf "/usr/share/zoneinfo/${TZ_HOST:-America/Sao_Paulo}" /etc/localtime; echo "${TZ_HOST:-America/Sao_Paulo}" > /etc/timezone
apt-get update
apt-get install -y locales
sed -i 's/^# *pt_BR.UTF-8/pt_BR.UTF-8/' /etc/locale.gen; locale-gen >/dev/null; update-locale LANG=pt_BR.UTF-8

passo "pacotes (alguns minutos)"
PACOTES="sway swaybg swayidle grim wtype wf-recorder xwayland seatd libinput-bin dbus dbus-user-session
 python3 python3-gi python3-gi-cairo python3-cairo gir1.2-gtk-4.0 gir1.2-adw-1
 libgtk4-layer-shell0 gir1.2-gtk4layershell-1.0 libgtk-4-media-gstreamer
 gstreamer1.0-plugins-good gstreamer1.0-plugins-bad gstreamer1.0-libav
 python3-paho-mqtt python3-pil python3-requests python3-websocket python3-dbus python3-pywayland python3-pyftpdlib python3-openssl wl-clipboard
 pipewire pipewire-pulse wireplumber alsa-utils bluez mpd mpc
 fonts-noto-core fonts-material-design-icons-iconfont curl ca-certificates sudo shortwave"
tem chromium && PACOTES+=" chromium chromium-l10n flatpak gnome-software gnome-software-plugin-flatpak"
case "${GPU_TIPO:-}" in intel) PACOTES+=" intel-media-va-driver mesa-va-drivers" ;; amd) PACOTES+=" mesa-va-drivers" ;; esac
# shellcheck disable=SC2086
apt-get install -y --no-install-recommends $PACOTES

passo "usuario som e grupos"
getent group input  >/dev/null || groupadd -g 996 input
getent group render >/dev/null || groupadd -g 992 render
# os ids precisam bater com o mapa do LXC (input 996 -> host 100996; render 992 -> render do host)
[ "$(getent group input | cut -d: -f3)" = 996 ]  || groupmod -g 996 input  || echo "[caixinha] AVISO: grupo input nao ficou com gid 996"
[ "$(getent group render | cut -d: -f3)" = 992 ] || groupmod -g 992 render || echo "[caixinha] AVISO: grupo render nao ficou com gid 992"
id som >/dev/null 2>&1 || useradd -m -u 2000 -s /usr/sbin/nologin som
usermod -aG audio,video,input,render,sudo som

passo "arquivos da caixinha"
copia_programa
mkdir -p /etc/multimidia /etc/caixinha /etc/chromium.d /etc/sudoers.d
cp -a "$SRC/etc/multimidia/." /etc/multimidia/
cp -a "$SRC/etc/caixinha/." /etc/caixinha/
cp -a "$SRC/etc/systemd/system/." /etc/systemd/system/
rm -f /etc/sudoers.d/som-admin  # virou 00-som-admin (tem que ser lida antes das regras sem senha)
cp -a "$SRC/etc/sudoers.d/." /etc/sudoers.d/; chmod 440 /etc/sudoers.d/*
if tem chromium; then  # a extensao da casa: downloads na barra e a janela de busca (so conversa com a propria caixinha)
  cp -a "$SRC/etc/chromium.d/." /etc/chromium.d/
  mkdir -p /etc/chromium/native-messaging-hosts /usr/share/chromium/extensions
  cp -a "$SRC/etc/chromium/native-messaging-hosts/." /etc/chromium/native-messaging-hosts/
  cp -a "$SRC/usr/share/chromium/extensions/." /usr/share/chromium/extensions/; chmod 755 /usr/local/bin/caixinha-navegador
  # link clicado em qualquer app abre uma aba no Chromium de sempre
  mkdir -p /usr/share/applications; cp "$SRC/usr/share/applications/caixinha-link.desktop" /usr/share/applications/; chmod 755 /usr/local/bin/caixinha-link
  install -d -o som -g "$(id -gn som)" /home/som/.config
  for t in http https; do runuser -u som -- env HOME=/home/som XDG_CONFIG_HOME=/home/som/.config xdg-mime default caixinha-link.desktop "x-scheme-handler/$t" || true; done
fi
cp "$SRC/etc/mpd.conf" /etc/mpd.conf
if [ -d /etc/ssh/sshd_config.d ]; then  # terminal pelo app do Windows: so por chave
  cp "$SRC/etc/ssh/sshd_config.d/caixinha.conf" /etc/ssh/sshd_config.d/ && usermod -s /bin/bash som; mkdir -p /run/sshd; sshd -t && systemctl try-restart ssh || rm -f /etc/ssh/sshd_config.d/caixinha.conf
fi
mkdir -p /home/som/.config
cp -a "$SRC/home/som/.config/pipewire" "$SRC/home/som/.config/wireplumber" /home/som/.config/

# configs com segredo: comecam vazias (preenchidas depois no app Conexoes)
vazio() { sed -E '/^#/!s/^([A-Z_]+)=.*/\1=/' "$1"; }
vazio /etc/multimidia/ha.env.exemplo       > /etc/multimidia/ha.env
vazio /etc/multimidia/proxmox.env.exemplo  > /etc/multimidia/proxmox.env
vazio /etc/multimidia/sunshine.creds.exemplo > /etc/multimidia/sunshine.creds
vazio /etc/caixinha/mqtt.env.exemplo | sed 's/^MQTT_PORT=$/MQTT_PORT=1883/' > /etc/caixinha/mqtt.env
vazio /etc/multimidia/frigate.env > /etc/multimidia/frigate.env.novo && mv /etc/multimidia/frigate.env.novo /etc/multimidia/frigate.env
rm -f /etc/multimidia/*.exemplo /etc/caixinha/*.exemplo
chown root:som /etc/multimidia/ha.env /etc/multimidia/proxmox.env /etc/multimidia/sunshine.creds /etc/caixinha/mqtt.env /etc/multimidia/frigate.env
chmod 660 /etc/multimidia/ha.env /etc/multimidia/proxmox.env /etc/multimidia/sunshine.creds /etc/caixinha/mqtt.env /etc/multimidia/frigate.env

passo "som"
if [ "${SOM:-nenhum}" = nenhum ]; then
  rm -f /home/som/.config/pipewire/pipewire.conf.d/50-caixinha-usb.conf /etc/systemd/system/caixinha-pipewire.service.d/volume-placa.conf
else
  sed -i -E "s/hw:[0-9]+,0/hw:$SOM,0/; s/node.description = \".*\"/node.description = \"Caixinha\"/" /home/som/.config/pipewire/pipewire.conf.d/50-caixinha-usb.conf
  sed -i -E "s/amixer -c [0-9]+/amixer -c $SOM/" /etc/systemd/system/caixinha-pipewire.service.d/volume-placa.conf
fi

passo "Bluetooth: ${BT:-nao}"
# sem Bluetooth: o D-Bus do sistema e o do proprio container
[ "${BT:-nao}" = sim ] || sed -i '/^DBUS_SYSTEM_BUS_ADDRESS=/d' /etc/caixinha/ambiente

passo "tela: ${ORIENTACAO:-retrato}"
mkdir -p /var/lib/multimidia /var/log/multimidia
if [ "${ORIENTACAO:-retrato}" = paisagem ]; then M=1280x720; else M=720x1280; fi
printf '# escolhido no instalador (%s); muda em Ajustes > Tela\noutput HEADLESS-1 mode %s@60Hz\n' "${ORIENTACAO:-retrato}" "$M" \
  > /var/lib/multimidia/tela.conf

if [ "${GPU_TIPO:-}" = nvidia ]; then
  passo "bibliotecas NVIDIA $NVIDIA_VERSAO (sem modulo: o do host)"
  if [ ! -e /usr/lib/x86_64-linux-gnu/libnvidia-egl-gbm.so.1 ] || ! nvidia-smi >/dev/null 2>&1; then
    curl -fL -o /root/nvidia.run "https://download.nvidia.com/XFree86/Linux-x86_64/$NVIDIA_VERSAO/NVIDIA-Linux-x86_64-$NVIDIA_VERSAO.run"
    sh /root/nvidia.run --silent --no-kernel-module --no-questions --ui=none --no-nouveau-check --no-x-check || \
      echo "[caixinha] AVISO: o instalador NVIDIA reclamou; veja /var/log/nvidia-installer.log"
    rm -f /root/nvidia.run
  fi
fi

gh_url() {  # ultima versao no GitHub -> URL do arquivo cujo nome bate com a expressao
  curl -fsSL "https://api.github.com/repos/$1/releases/latest" | python3 -c '
import json, re, sys
for a in json.load(sys.stdin).get("assets", []):
    if re.search(sys.argv[1], a["name"]): print(a["browser_download_url"]); break' "$2"
}

if tem sunshine; then
  passo "Sunshine"
  u=$(gh_url LizardByte/Sunshine 'debiantrixie_amd64\.deb$')
  curl -fL -o /root/sunshine.deb "$u" && apt-get install -y /root/sunshine.deb && rm -f /root/sunshine.deb
  case "${GPU_TIPO:-}" in nvidia) enc=nvenc ;; intel|amd) enc=vaapi ;; *) enc=software ;; esac
  sed -i "s/^encoder = .*/encoder = $enc/" /etc/multimidia/sunshine.conf
else
  sed -i 's#^exec_always /usr/local/bin/multimidia-sunshine#\# (sem Sunshine) exec_always /usr/local/bin/multimidia-sunshine#' /etc/multimidia/sway.conf
fi

if tem lanmouse; then
  passo "Lan Mouse"
  u=$(gh_url feschber/lan-mouse '^lan-mouse-linux-x86_64$')
  curl -fL -o /usr/local/bin/lan-mouse "$u" && chmod 755 /usr/local/bin/lan-mouse
  mkdir -p /home/som/.config/lan-mouse
  [ -f /home/som/.config/lan-mouse/config.toml ] || printf '# Lan Mouse da caixinha (configure o PC no app Conexoes)\nport = 4242\n' \
    > /home/som/.config/lan-mouse/config.toml
fi

if tem ytmusic; then
  passo "YouTube Music"
  u=$(gh_url pear-devs/pear-desktop '_amd64\.deb$')
  curl -fL -o /root/ytmusic.deb "$u" && apt-get install -y /root/ytmusic.deb && rm -f /root/ytmusic.deb
  d="/home/som/.config/YouTube Music"; mkdir -p "$d"
  [ -f "$d/config.json" ] || cat > "$d/config.json" <<'EOF'
{ "options": { "hideMenu": true },
  "plugins": { "api-server": { "enabled": true, "hostname": "127.0.0.1", "port": 26538,
                               "authStrategy": "AUTH_AT_FIRST", "useHttps": false } } }
EOF
fi

if tem chromium; then
  passo "Flathub (Loja)"
  su -s /bin/sh som -c 'HOME=/home/som flatpak --user remote-add --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo' || \
    echo "[caixinha] AVISO: nao deu para adicionar o Flathub agora (a Loja tenta de novo)"
fi

passo "icones do painel Casa e papeis de parede"
mkdir -p /usr/local/share/fonts/mdi
curl -fsSL -o /usr/local/share/fonts/mdi/materialdesignicons-webfont.ttf \
  https://raw.githubusercontent.com/Templarian/MaterialDesign-Webfont/master/fonts/materialdesignicons-webfont.ttf || \
  echo "[caixinha] AVISO: fonte MDI nao baixou (o painel Casa fica sem alguns icones)"
fc-cache -f >/dev/null 2>&1 || true
/usr/local/sbin/baixar-papeis || echo "[caixinha] AVISO: papeis de parede nao baixaram (rode /usr/local/sbin/baixar-papeis depois)"

passo "permissoes"
chown -R som:som /home/som /var/lib/multimidia /var/log/multimidia
mkdir -p /var/lib/mpd/music /var/lib/mpd/playlists && chown -R som:som /var/lib/mpd

passo "servicos"
systemctl daemon-reload
SERV="seatd caixinha-pipewire caixinha-pipewire-pulse caixinha-wireplumber caixinha-som-vigia caixinha-bt mpd multimidia-sessao multimidia-toque-reinicia"
tem lanmouse && SERV+=" lan-mouse-caixinha"
# shellcheck disable=SC2086
systemctl enable $SERV
tem lanmouse || systemctl disable lan-mouse-caixinha 2>/dev/null || true

rm -rf /root/caixinha /root/caixinha.tar.gz
passo "pronto (o container vai reiniciar)"
