#!/bin/bash
# Sobe a interface numa tela virtual e fotografa (so para a copia de teste). Rodar como som.
# uso: interface_virtual.sh pasta-do-codigo foto.png
export XDG_RUNTIME_DIR=/run/som WLR_BACKENDS=headless WLR_LIBINPUT_NO_DEVICES=1 WLR_RENDERER=pixman LIBSEAT_BACKEND=noop
export GSK_RENDERER=cairo GDK_BACKEND=wayland LANG=pt_BR.UTF-8 TZ=America/Sao_Paulo GTK_THEME=Adwaita:dark
unset WAYLAND_DISPLAY DISPLAY SWAYSOCK
C=$(mktemp); L=$(mktemp); rm -f "$2"
cat > "$C" <<F
output HEADLESS-1 mode 1080x1920 scale 1.5
default_border none
exec env LD_PRELOAD=/usr/lib/x86_64-linux-gnu/libgtk4-layer-shell.so.0 python3 $1/multimidia.py > $L 2>&1
F
dbus-run-session timeout 32 sway -c "$C" >/dev/null 2>&1 &
sleep 26
S=$(ls -t /run/som/wayland-* 2>/dev/null | grep -v lock | head -1)
WAYLAND_DISPLAY=$(basename "$S") grim "$2" && echo "foto ok"
curl -s -m 3 http://127.0.0.1:8097/status; echo
wait
grep -vE "^$" "$L" | cut -c1-200 | tail -25; echo "erros de Python: $(grep -c Traceback "$L")"; rm -f "$C" "$L"
