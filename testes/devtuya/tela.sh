#!/bin/bash
# Roda na caixinha como som. A tela real nao e tocada: pasta, soquetes e tela proprios.
C=/opt/cx2tuya; O=$C/ct/opt; export XDG_RUNTIME_DIR=/run/som/tktuya; R=$XDG_RUNTIME_DIR; V=/tmp/cxtuya; rm -rf /run/som/tktuya /tmp/cxtuya; mkdir -p $R $V/fotos $V/casa/.cache $V/disp; chmod 700 $R
[ -d /tmp/varT ] || { echo "falta /tmp/varT (dados de mentira)"; exit 1; }; cp -a /tmp/varT $V/var; cp $V/var/inicio2.json $V/var/inicio2-tuya.json
export CX_VAR=$V/var CX_CASA=$V/casa XDG_CACHE_HOME=$V/casa/.cache CX_ARRUMACAO=inicio2-tuya.json CX_BANDEJA=bandeja-tuya.json CX_MINUTO=60 CX_GIRO=0 CX_LOGO=0 CX_FTP=$R/ftp.sock CX_CHROMIUM="--user-data-dir=$V/crt" HOME=/home/som LANG=pt_BR.UTF-8 TZ=America/Sao_Paulo
export DISP_SOQUETE=$R/motor.sock DISP_DADOS=$V/disp TUYA_CLIENTE=x QUIRON_SOQUETE=$R/quiron.sock PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1 CXV=$V CXO=$O CXM=$C/motor
export WLR_BACKENDS=headless WLR_LIBINPUT_NO_DEVICES=1 WLR_RENDERER=pixman LIBSEAT_BACKEND=noop __EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/50_mesa.json LIBGL_ALWAYS_SOFTWARE=1 QT_QPA_PLATFORM=wayland QT_QUICK_CONTROLS_STYLE=Basic QT_WAYLAND_DISABLE_WINDOWDECORATION=1
export VOZ_URL=ws://127.0.0.1:9/ QUIRON_VOZ_AJUSTES=/nao-existe      # nunca a voz nem o microfone de verdade
unset WAYLAND_DISPLAY DISPLAY SWAYSOCK
python3 $C/motor/casa.py $V/disp/aparelhos.json $1; rm -f $C/motor/{morre,novos,escaneou}; timeout 90 python3 $C/motor/falso_mais.py > $V/motor.txt 2>&1 &
printf 'output HEADLESS-1 mode %s\ndefault_border none\nexec python3 %s > %s/log.txt 2>&1\n' "${2:-720x1280}" "$C/testes/devtuya/painel_passos.py $C/testes/devtuya/$1" $V > $R/sway.cfg
nice -n 19 dbus-run-session timeout -k 2 90 sway -c $R/sway.cfg >/dev/null 2>&1 &
for i in $(seq 170); do [ -e $V/fim ] && break; sleep .5; done
cat $V/passos.txt; [ -e $V/fim ] || echo "NAO TERMINOU"
echo "== avisos da tela"; grep -E "\.qml:|Traceback|Error" $V/log.txt $V/motor.txt | sed "s,file://$O/caixinha2/qml/,," | sort | uniq -c | sort -rn | cut -c1-260 | head -40
# para so o que nasceu aqui: processos com esta pasta de execucao
for s in TERM KILL; do for p in /proc/[0-9]*; do i=${p#/proc/}; [ $i = $$ ] || [ $i = $PPID ] || { tr '\0' '\n' < $p/environ; } 2>/dev/null | grep -qx "XDG_RUNTIME_DIR=/run/som/tktuya" && [ "$(ps -o comm= -p $i)" != bash ] && kill -$s $i 2>/dev/null; done; sleep 1; done
rm -rf /run/som/tktuya /tmp/cxtuya/var /tmp/cxtuya/casa /tmp/cxtuya/crt /tmp/cxtuya/disp
exit 0
