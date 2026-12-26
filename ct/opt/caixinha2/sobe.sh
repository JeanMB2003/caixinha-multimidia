#!/bin/bash
# Sobe a interface 2.0 no HDMI da NVIDIA (ou espera, se outro container estiver com a tela).
DONO=$(cat /mnt/estacao/dono 2>/dev/null)
# a placa com monitor; se nenhuma disser que tem (a NVIDIA as vezes demora a saber), a primeira
CARD=$(for c in /dev/dri/card*; do grep -qx connected /sys/class/drm/$(basename "$c")-*/status 2>/dev/null && echo "$c"; done | head -1)
[ -n "$CARD" ] || CARD=$(ls /dev/dri/card* 2>/dev/null | head -1)
if [ -n "$DONO" ] || [ -z "$CARD" ]; then echo "virtual - dono=$DONO" > "$XDG_RUNTIME_DIR/tela-modo"; exec sleep infinity; fi
# HDMI primeiro (modo_tela.py); se ele falhar, a primeira saida ligada, como antes
SAIDA=$(python3 /opt/caixinha2/ajustes/modo_tela.py "$CARD")
[ -n "$SAIDA" ] || { SAIDA=HDMI; for d in /sys/class/drm/$(basename "$CARD")-*; do [ "$(cat "$d/status")" = connected ] && SAIDA=$(basename "$d" | sed "s/^card[0-9]*-//") && break; done; }
echo "hdmi $SAIDA $(basename "$CARD")" > "$XDG_RUNTIME_DIR/tela-modo"
cfg="$XDG_RUNTIME_DIR/eglfs.json"
# com a resolucao escolhida em Ajustes > Tela; qualquer erro ali cai na do monitor
python3 /opt/caixinha2/ajustes/modo_tela.py "$CARD" "$SAIDA" > "$cfg" && [ -s "$cfg" ] || printf '{"device":"%s","hwcursor":false,"pbuffers":true}\n' "$CARD" > "$cfg"
acha() { for e in /dev/input/event*; do n=$(cat /sys/class/input/$(basename "$e")/device/name 2>/dev/null); [ "$n" = "$1" ] && { echo "$e"; return; }; done; }
export QT_QPA_PLATFORM=eglfs QT_QPA_EGLFS_INTEGRATION=${CX_EGLFS:-eglfs_kms} QT_QPA_EGLFS_KMS_CONFIG=$cfg QT_QPA_EGLFS_ALWAYS_SET_MODE=1
export QT_QPA_EGLFS_HIDECURSOR=1 QT_QPA_ENABLE_TERMINAL_KEYBOARD=1 QT_QPA_EGLFS_NO_LIBINPUT=1
T=$(acha "ELAN Touchscreen"); [ -n "$T" ] && export QT_QPA_EVDEV_TOUCHSCREEN_PARAMETERS=$T
# so na NVIDIA: em Intel e AMD estas escolhas impedem a tela de abrir
BUF='linux-dmabuf-unstable-v1;wayland-egl'
grep -qx DRIVER=nvidia "/sys/class/drm/$(basename "$CARD")/device/uevent" 2>/dev/null && { export GBM_BACKEND=nvidia-drm __GLX_VENDOR_LIBRARY_NAME=nvidia; BUF='linux-dmabuf-unstable-v1;wayland-eglstream-controller;wayland-egl'; }
# com mais de um monitor, a animacao segue o relogio, e nao um passo fixo tirado do primeiro monitor (na tela virtual o desvio caiu de 4-7 ms para cerca de 1)
export QSG_USE_SIMPLE_ANIMATION_DRIVER=1
export QSG_RENDER_LOOP=threaded QT_QUICK_CONTROLS_STYLE=Basic
# nenhum app esta aberto agora: trava que sobrou de outra sessao impede Chromium e YT Music de abrir
rm -f ~/.config/chromium/Singleton* ~/.config/YouTube\ Music/Singleton*
export QT_WAYLAND_CLIENT_BUFFER_INTEGRATION=${CX_BUF:-$BUF}
cd /var/log/multimidia && [ -s ui2.log ] && cp -f ui2.log ui2.log.1
export PYTHONFAULTHANDLER=1
exec dbus-run-session -- sh -c 'echo $DBUS_SESSION_BUS_ADDRESS > /run/som/sessao-dbus; mpris-proxy >/dev/null 2>&1 & exec python3 /opt/caixinha2/painel.py > /var/log/multimidia/ui2.log 2>&1'
