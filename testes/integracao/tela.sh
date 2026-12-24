#!/bin/bash
# Roda na caixinha como som: interface numa tela virtual propria + motor e Quiron de verdade, com aparelhos de mentira. A tela real nao e tocada.
C=/opt/cx2integra; export XDG_RUNTIME_DIR=/run/som/tkint; R=$XDG_RUNTIME_DIR; V=/tmp/cxint-tela; rm -rf $R $V; mkdir -p $R $V/fotos $V/casa/.cache; chmod 700 $R
[ -d /tmp/varT ] || { echo "falta /tmp/varT (dados de mentira)"; exit 1; }; cp -a /tmp/varT $V/var; cp $V/var/inicio2.json $V/var/inicio2-cxint.json
export CX_VAR=$V/var CX_CASA=$V/casa XDG_CACHE_HOME=$V/casa/.cache CX_ARRUMACAO=inicio2-cxint.json CX_BANDEJA=bandeja-cxint.json CX_MINUTO=60 CX_GIRO=0 CX_LOGO=0 CX_FTP=$R/ftp.sock CX_CHROMIUM="--user-data-dir=$V/crt" HOME=/home/som LANG=pt_BR.UTF-8 TZ=America/Sao_Paulo
export VOZ_URL=ws://127.0.0.1:9/ QUIRON_VOZ_AJUSTES=/nao-existe      # nunca o microfone de verdade
export DISP_SOQUETE=$R/motor.sock QUIRON_SOQUETE=$R/quiron.sock QUIRON_CAIXINHA=$R/caixinha2.sock QUIRON_DADOS=$V/var QUIRON_SAIDAS=http://127.0.0.1:9 QUIRON_BLUETOOTH=unix:path=/nao-existe QUIRON_HUB=127.0.0.1:9 QUIRON_OLLAMA=127.0.0.1:9 PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1
export WLR_BACKENDS=headless WLR_LIBINPUT_NO_DEVICES=1 WLR_RENDERER=pixman LIBSEAT_BACKEND=noop __EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/50_mesa.json LIBGL_ALWAYS_SOFTWARE=1 QT_QPA_PLATFORM=wayland QT_QUICK_CONTROLS_STYLE=Basic QT_WAYLAND_DISABLE_WINDOWDECORATION=1
unset WAYLAND_DISPLAY DISPLAY SWAYSOCK
mkdir -p $V/disp; python3 $C/testes/integracao/casa.py $V/disp/aparelhos.json
DISP_DADOS=$V/disp TUYA_CLIENTE=x timeout 75 python3 $C/motor2/falso.py > $V/motor.txt 2>&1 &
timeout 75 python3 $C/ct/opt/quiron/servico.py > $V/quiron.txt 2>&1 &
printf 'output HEADLESS-1 mode 720x1280\ndefault_border none\nexec python3 %s/tela/painel.py > %s/log.txt 2>&1\n' $C $V > $R/sway.cfg
nice -n 19 dbus-run-session timeout -k 2 75 sway -c $R/sway.cfg >/dev/null 2>&1 &
for i in $(seq 70); do [ -S $R/caixinha2.sock ] && [ -S $R/quiron.sock ] && break; grep -q Traceback $V/log.txt 2>/dev/null && break; sleep .4; done; sleep 4
timeout 50 python3 $C/testes/integracao/tela_passos.py $V 17700; r=$?
grep -hE "Error|Traceback|error:|is not defined|Cannot read|Unable to assign" $V/log.txt $V/quiron.txt $V/motor.txt | sort | uniq -c | sort -rn | cut -c1-220 | head -12
# para so o que nasceu aqui: processos com esta pasta de execucao
for s in TERM KILL; do for p in /proc/[0-9]*; do i=${p#/proc/}; [ $i = $$ ] || [ $i = $PPID ] || { tr '\0' '\n' < $p/environ; } 2>/dev/null | grep -qx "XDG_RUNTIME_DIR=$R" && [ "$(ps -o comm= -p $i)" != bash ] && kill -$s $i 2>/dev/null; done; sleep 1; done; rm -rf $R $V/var $V/casa $V/crt $V/disp
exit $r
