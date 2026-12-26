#!/bin/bash
# Uma janela do Chromium entre a caixinha e o segundo monitor, na interface de verdade, em duas telas virtuais. Roda na caixinha, como root:
#   bash testes/duas_telas.sh pasta-do-codigo pasta-das-fotos       (pasta-do-codigo: a que tem caixinha2 e multimidia)
# Tudo em copia propria, sem rede, sem os soquetes, o som e o brilho de verdade. Uma tela virtual por vez.
A=$(cd "$(dirname "$0")" && pwd); O=$(realpath "$1"); F=$(realpath "$2"); [ -d /tmp/varT ] || { echo "falta /tmp/varT (dados de mentira)"; exit 1; }
# a trava: duas provas que esperavam ja comecaram no mesmo instante e a carga foi a 66. Tambem espera a maquina acalmar
exec 9> /run/cx2-prova.trava; flock -n 9 || { echo "outra prova esta rodando: espere"; exit 9; }
awk '{exit $1 > 6}' /proc/loadavg || { echo "carga alta: espere"; exit 9; }
for p in /proc/[0-9]*/environ; do tr '\0' '\n' < "$p" 2>/dev/null | grep -qx WLR_BACKENDS=headless && { echo "outra tela virtual esta aberta: espere"; exit 9; }; done
# no maximo 1,5 GB e metade dos nucleos: sem isto a prova enche a memoria da caixinha e a tela de quem esta usando para
LEVA=1500; PRECISA=1900; [ "$PARTES" = nossos -o "$PARTES" = par -o "$PARTES" = par2 -o "$PARTES" = par3 -o "$PARTES" = par4 -o "$PARTES" = tela ] && LEVA=1100 PRECISA=1500      # sem o Chromium: cabe com os apps da pessoa abertos
NUCLEOS=200%; [ "${PARTES#varios}" != "$PARTES" ] && LEVA=3500 PRECISA=5000 NUCLEOS=300%      # muitos monitores
[ "$(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo)" -gt $PRECISA ] || { echo "pouca memoria livre: espere"; exit 9; }
LIMITE="systemd-run --scope -q -p MemoryMax=${LEVA}M -p MemorySwapMax=0 -p CPUQuota=$NUCLEOS"      # vale tambem para compilar
T=$(mktemp -d /tmp/cxduas.XXXX); trap 'rm -rf "$T"' EXIT; mkdir -p "$T/run" "$T/casa/.cache"; cp -a "$O" "$T/c"; cp -a /tmp/varT "$T/var"; cp "$A/duas_telas.py" "$A/clique_gtk.py" "$A/duas_telas.html" "$T/"
cp /opt/caixinha2/musica/*.so "$T/c/caixinha2/musica/"; grep -rlE "/opt/caixinha2|/opt/multimidia" "$T/c" --include=*.py --include=*.qml --include=*.sh | xargs sed -i "s,/opt/caixinha2,$T/c/caixinha2,g;s,/opt/multimidia,$T/c/multimidia,g"
# compilar demora: guarda o resultado enquanto o codigo C++ for o mesmo. Apagar no fim do trabalho
L=/tmp/cxduas-lib-$(cat "$T"/c/caixinha2/*.cpp "$A/duas_telas_dedo.cpp" | md5sum | cut -c1-12); if [ ! -f $L/dedo.so ]; then mkdir -p $L; I=/usr/include/x86_64-linux-gnu/qt6; V=$(ls $I/QtGui | grep "^6")
    $LIMITE g++ -fPIC -shared -std=c++17 -I$I -I$I/QtCore -I$I/QtGui -I$I/QtCore/$V -I$I/QtCore/$V/QtCore -I$I/QtGui/$V -I$I/QtGui/$V/QtGui "$A/duas_telas_dedo.cpp" -o "$T/dedo.so" -lQt6Gui -lQt6Core && $LIMITE bash "$T/c/caixinha2/compila.sh" && cp "$T/c/caixinha2/libtela.so" "$T/dedo.so" $L/ || { rm -rf $L; exit 1; }; fi
cp $L/*.so "$T/c/caixinha2/"
echo '{"ligada": true, "tenta": 1}' > "$T/var/segunda-tela.json"; # o Chromium das provas usa o nosso cabecalho; nas partes "cabeca" e "dele", o dele mesmo, como vem de fabrica
case ",$PARTES," in *,cabeca,*|*,dele,*|*,variosfilme,*|*,variosfilme1,*|*,variosmenu,*) ;; *) mkdir -p "$T/cr/Default"; echo '{"browser": {"custom_chrome_frame": false}}' > "$T/cr/Default/Preferences";; esac
mkdir -p "$T/casa/.config/glib-2.0/settings"; printf "[org/gnome/desktop/wm/preferences]\nbutton-layout='appmenu:minimize,maximize,close'\n" > "$T/casa/.config/glib-2.0/settings/keyfile"
GIRO=270; case ",$PARTES," in *,deitada,*) GIRO=0;; esac      # deitada: a propria caixinha na horizontal
chmod 700 "$T/run"; chown -R som "$T" "$F"
printf 'output HEADLESS-2 mode 1920x1080 position 0 0\noutput HEADLESS-1 mode %s position 1920 0\ndefault_border none\nfocus_follows_mouse no\nno_focus [title="segunda tela"]\nexec sh -c "swaymsg focus output HEADLESS-2; python3 -B %s/duas_telas.py %s %s > %s/log 2>&1; swaymsg exit"\n' "${LG:-1600x900}" "$T" "$T/c/caixinha2" "$F" "$T" > "$T/sway"
# MAIS="1280x720 720x1280": outros monitores, alem do LG
N=2; PX=$((1920 + ${LG%x*})); for m in $MAIS; do N=$((N + 1)); echo "output HEADLESS-$N mode $m position $PX 0" >> "$T/sway"; PX=$((PX + ${m%x*})); done
cat > "$T/vai" <<V
ip link set lo up; for d in /run/som /run/dbus /mnt/estacao; do [ -d \$d ] && mount -t tmpfs none \$d; done
case ",$PARTES," in *,loja,*) mkdir -p $T/casa/.local/share/flatpak; chown -R som $T/casa/.local; mount --bind /home/som/.local/share/flatpak $T/casa/.local/share/flatpak; mount -o remount,bind,ro $T/casa/.local/share/flatpak;; esac      # a loja de verdade, com os apps so para leitura e sem rede: clicar em Instalar nao instala nada
mkdir -p $T/logs; chown som $T/logs; mount --bind $T/logs /var/log/multimidia      # os registros dos apps da prova nao se misturam com os de verdade
exec runuser -u som -- env -i APP_WAYLAND_DEBUG=$DBGW ${RITMO:+QSG_USE_SIMPLE_ANIMATION_DRIVER=$RITMO} PATH="$PATH" HOME=$T/casa LANG=pt_BR.UTF-8 TZ=America/Sao_Paulo XDG_RUNTIME_DIR=$T/run XDG_CACHE_HOME=$T/casa/.cache CX_VAR=$T/var CX_CASA=$T/casa CX_LOGO=0 CX_TAM_BOM="$CX_TAM_BOM" GSETTINGS_BACKEND=keyfile CX_GIRO=$GIRO CX_MINUTO=60 CX_FTP=$T/run/ftp.sock \
 CX_CHROMIUM="--user-data-dir=$T/cr --test-type --no-sandbox --disable-gpu --no-first-run file://$T/duas_telas.html" VOZ_URL=ws://127.0.0.1:9/ QUIRON_VOZ_AJUSTES=/nao-existe DISP_SOQUETE=$T/run/motor.sock QUIRON_SOQUETE=$T/run/quiron.sock DBUS_SYSTEM_BUS_ADDRESS=unix:path=/nao-existe \
 WLR_BACKENDS=headless WLR_HEADLESS_OUTPUTS=$N WLR_LIBINPUT_NO_DEVICES=1 WLR_RENDERER=pixman LIBSEAT_BACKEND=noop __EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/50_mesa.json LIBGL_ALWAYS_SOFTWARE=1 QT_QPA_PLATFORM=wayland QT_QUICK_CONTROLS_STYLE=Basic QT_WAYLAND_DISABLE_WINDOWDECORATION=1 PYTHONUTF8=1 PARTES="$PARTES" LADO="$LADO" \
 nice -n 15 dbus-run-session timeout -k 3 ${TEMPO:-150} sway -c $T/sway
V
$LIMITE unshare -n -m -p -f --mount-proc bash "$T/vai" > "$T/sway.txt" 2>&1      # processos proprios: ao terminar, nao sobra nenhum
[ -z "$DBGW" ] || cp "$T/logs/apps2.log" $F/way.log
grep -E "^(ok|FALHOU|mede|falhas)" "$T/log"; echo "-- avisos:"; grep -vE "^(ok|FALHOU|mede|falhas)" "$T/log" | grep -E "qml|QML|Traceback|Error|segunda|egmentation|qt\." | sort | uniq -c | sort -rn | cut -c1-230 | head -${AVISOS:-15}
grep -q "^falhas: 0" "$T/log" || { tail -n 5 "$T/log" "$T/sway.txt"; exit 1; }
