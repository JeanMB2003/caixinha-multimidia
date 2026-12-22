#!/bin/bash
# Sobe a 2.0 numa tela virtual e fotografa cada passo (so na copia, como som). uso: painel_virtual.sh pasta "cmd1|cmd2|..."
export XDG_RUNTIME_DIR=/run/som WLR_BACKENDS=headless WLR_LIBINPUT_NO_DEVICES=1 WLR_RENDERER=pixman LIBSEAT_BACKEND=noop LANG=pt_BR.UTF-8 TZ=America/Sao_Paulo CX_GIRO=0
export __EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/50_mesa.json LIBGL_ALWAYS_SOFTWARE=1 QT_QPA_PLATFORM=wayland QT_QUICK_CONTROLS_STYLE=Basic QT_WAYLAND_DISABLE_WINDOWDECORATION=1
unset WAYLAND_DISPLAY DISPLAY SWAYSOCK; mkdir -p "$1"; rm -f "$1"/*.png /run/som/caixinha2.sock; C=$(mktemp); L=$1/log.txt
printf 'output HEADLESS-1 mode 720x1280\ndefault_border none\nexec python3 /opt/caixinha2/painel.py > %s 2>&1\n' "$L" > "$C"
dbus-run-session timeout -k 3 ${3:-60} sway -c "$C" >/dev/null 2>&1 &
diz() { python3 - "$1" <<'P'
import socket,sys
s=socket.socket(socket.AF_UNIX);s.settimeout(15);s.connect("/run/som/caixinha2.sock");s.sendall(sys.argv[1].encode());print(sys.argv[1],"->",s.recv(400).decode().strip())
P
}
sleep 2; for i in $(seq 30); do [ -S /run/som/caixinha2.sock ] && break; pgrep -f "^python3 /opt/caixinha2/painel.py" >/dev/null || { echo "saiu sozinho"; P=(); grep -v "of null" "$L" | tail -30; pkill -x sway; exit 1; }; sleep .5; done; sleep 4
n=0; IFS='|' read -ra P <<< "$2"; for p in "${P[@]}"; do case "$p" in dorme*) sleep "${p#dorme }";; foto) n=$((n+1)); diz "foto $1/$n.png";; *) diz "$p";; esac; done
pkill -f "^python3 /opt/caixinha2/painel.py"; sleep 1; pkill -9 -f "^python3 /opt/caixinha2/painel.py" && echo "NAO SAIU SOZINHO"; grep -v "of null" "$L" | cut -c1-260 | tail -40; pkill -x sway; rm -f "$C"
