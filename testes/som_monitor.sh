#!/bin/bash
# O som pelo monitor com placa de mentira. Roda na caixinha, como root:  bash testes/som_monitor.sh pasta-do-codigo
# PipeWire e WirePlumber proprios, sem /dev/snd, sem rede e em pasta propria: nao toca no som de quem esta usando. Uns 30 segundos.
A=$(cd "$(dirname "$0")" && pwd); O=$(realpath "$1"); T=$(mktemp -d /tmp/cxsom.XXXX); trap 'rm -rf "$T"' EXIT
exec 9> /run/cx2-prova.trava; flock -n 9 || { echo "outra prova esta rodando: espere"; exit 9; }
mkdir -p "$T"/{run,bin,.config/pipewire/pipewire.conf.d,b}; cp -r "$O/caixinha-bt" "$T/cod"; cp "$A/som_monitor.py" "$T/"; cp -r /home/som/.config/wireplumber "$T/.config/"
cp /home/som/.config/pipewire/pipewire.conf.d/50-caixinha-usb.conf "$T/.config/pipewire/pipewire.conf.d/50.conf"
printf '#!/bin/sh\ncat %s/b/amixer.txt\n' "$T" > "$T/bin/amixer"; chmod 755 "$T/bin/amixer"
printf '</usr/share/alsa/alsa.conf>\npcm.!hw { @args [ CARD DEV SUBDEV ] @args.CARD { type string default "0" } @args.DEV { type integer default 0 } @args.SUBDEV { type integer default 0 } type null }\n' > "$T/asound.conf"
cat > "$T/vai" <<V
mount -t tmpfs none /dev/snd; mount -t tmpfs none /run/som 2>/dev/null; mount -t tmpfs none /run/dbus 2>/dev/null
exec runuser -u som -- env -i PATH=$T/bin:/usr/bin:/bin HOME=$T XDG_RUNTIME_DIR=$T/run ALSA_CONFIG_PATH=$T/asound.conf DBUS_SYSTEM_BUS_ADDRESS=unix:path=/nao-existe DBUS_SESSION_BUS_ADDRESS=unix:path=/nao-existe \
 bash -c 'pipewire > $T/pw.log 2>&1 & sleep 1; wireplumber > $T/wp.log 2>&1 & pipewire-pulse > $T/pp.log 2>&1 & sleep 2; timeout -k 3 100 python3 -B $T/som_monitor.py $T/b $T/cod $T'
V
chown -R som "$T"; systemd-run --scope -q -p MemoryMax=600M -p MemorySwapMax=0 -p CPUQuota=100% unshare -n -m -p -f --mount-proc bash "$T/vai" 2>&1 | tee "$T/s"
grep -q "^falhas: 0" "$T/s" || { tail -n 12 "$T/pw.log" "$T/wp.log" "$T/pp.log"; exit 1; }
