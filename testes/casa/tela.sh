#!/bin/bash
# Roda na caixinha como som. A tela real nao e tocada: pasta, soquetes e tela proprios.
C=/opt/cx2casa; export XDG_RUNTIME_DIR=/run/som/tkcasa; R=$XDG_RUNTIME_DIR; V=/tmp/casa-tela; rm -rf $R $V; mkdir -p $R $V/fotos $V/casa/.cache $V/disp; chmod 700 $R
[ -d /tmp/varT ] || { echo "falta /tmp/varT (dados de mentira)"; exit 1; }; cp -a /tmp/varT $V/var; cp $V/var/inicio2.json $V/var/inicio2-casa.json; rm -f $V/var/casa_local.json
export CX_VAR=$V/var CX_CASA=$V/casa XDG_CACHE_HOME=$V/casa/.cache CX_ARRUMACAO=inicio2-casa.json CX_BANDEJA=bandeja-casa.json CX_MINUTO=60 CX_GIRO=0 CX_LOGO=0 CX_FTP=$R/ftp.sock CX_CHROMIUM="--user-data-dir=$V/crt" HOME=/home/som LANG=pt_BR.UTF-8 TZ=America/Sao_Paulo
export VOZ_URL=ws://127.0.0.1:9/ QUIRON_VOZ_AJUSTES=/nao-existe      # nunca o microfone de verdade
export DISP_SOQUETE=$R/motor.sock DISP_DADOS=$V/disp TUYA_CLIENTE=x QUIRON_SOQUETE=$R/quiron.sock PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1
export WLR_BACKENDS=headless WLR_LIBINPUT_NO_DEVICES=1 WLR_RENDERER=pixman LIBSEAT_BACKEND=noop __EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/50_mesa.json LIBGL_ALWAYS_SOFTWARE=1 QT_QPA_PLATFORM=wayland QT_QUICK_CONTROLS_STYLE=Basic QT_WAYLAND_DISABLE_WINDOWDECORATION=1
unset WAYLAND_DISPLAY DISPLAY SWAYSOCK
python3 $C/motor/casa.py $V/disp/aparelhos.json; timeout 75 python3 $C/motor/falso.py > $V/motor.txt 2>&1 &
python3 - $V <<'P'
import json, os, socket, sys, time
for _ in range(60):
    try:
        s = socket.socket(socket.AF_UNIX); s.connect(os.environ["DISP_SOQUETE"]); n = {l["nome"]: l["num"] for a in json.loads(s.makefile().readline())["estado"]["meus"] for l in a["luzes"]}
        if "Quarto" in n and "Teto" in n: break
    except OSError: pass
    time.sleep(.25)
json.dump({"fonte": "tuya", "luzes": {"light.lampada_cozinha": n["Cozinha"], "light.spot": n["Spot"], "light.lampada_quarto_2": n["Quarto"], "light.lampada_banheiro": n["Varanda"], "light.lampada_garagem": n["Corredor"]}}, open(sys.argv[1] + "/var/casa_local.json", "w"))
P
P=$C/ct/opt/caixinha2/painel.py; case "$PASSOS" in tela_cor|tela_link|tela_barra) false;; esac || P="$C/testes/casa/painel_toque.py $P $V/toque"
printf 'output HEADLESS-1 mode 720x1280\ndefault_border none\nexec python3 %s > %s/log.txt 2>&1\n' "$P" $V > $R/sway.cfg
nice -n 19 dbus-run-session timeout -k 2 70 sway -c $R/sway.cfg >/dev/null 2>&1 &
for i in $(seq 70); do [ -S $R/caixinha2.sock ] && break; grep -q Traceback $V/log.txt 2>/dev/null && break; sleep .4; done; sleep 4
timeout 45 python3 $C/testes/casa/${PASSOS:-tela_passos}.py $V; r=$?
grep -hE "Error|Traceback|error:|is not defined|Cannot read|Unable to assign" $V/log.txt $V/motor.txt | sort | uniq -c | sort -rn | cut -c1-220 | head -12
# para so o que nasceu aqui: processos com esta pasta de execucao
for s in TERM KILL; do for p in /proc/[0-9]*; do i=${p#/proc/}; [ $i = $$ ] || [ $i = $PPID ] || { tr '\0' '\n' < $p/environ; } 2>/dev/null | grep -qx "XDG_RUNTIME_DIR=$R" && [ "$(ps -o comm= -p $i)" != bash ] && kill -$s $i 2>/dev/null; done; sleep 1; done; rm -rf $R $V/var $V/casa $V/crt $V/disp
exit $r
