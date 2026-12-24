#!/bin/sh
# Prova do instalador do servidor de mensagens, com programas de mentira. Rodar na raiz do repositorio.
set -eu
S=$(mktemp -d); mkdir "$S/bin"; trap 'rm -rf "$S"' EXIT
printf '#!/bin/sh\necho "passwd $1" >> "%s/log"; sed -i "s/:.*/:HASH/" "$2"\n' "$S" > "$S/bin/mosquitto_passwd"
printf '#!/bin/sh\necho "systemctl $*" >> "%s/log"\n' "$S" > "$S/bin/systemctl"; printf '#!/bin/sh\n' > "$S/bin/chown"
command -v python3 >/dev/null && python3 -c 1 2>/dev/null || printf '#!/bin/sh\nexec python "$@"\n' > "$S/bin/python3"
chmod +x "$S"/bin/*; export PATH="$S/bin:$PATH" ENVM="$S/m.env" SENHAS="$S/senhas"
printf '# c\nMQTT_HOST=velho\nMQTT_PORT=1883\nMQTT_USER=u\nMQTT_PASS="fal=sa"\n' > "$ENVM"; cp "$ENVM" "$S/m0"
R="sh ct/opt/caixinha-bt/mensagens.sh"
$R > "$S/saida"; [ "$(tr -d '\r' < "$SENHAS")" = "u:HASH" ] && ! grep -q "fal=sa" "$S/saida" "$S/log" "$SENHAS"
$R --aqui; $R --aqui; grep -q '^MQTT_HOST=127.0.0.1$' "$ENVM"; [ "$(grep -c MQTT_HOST "$ENVM")" = 1 ]; grep -q '^MQTT_PASS="fal=sa"$' "$ENVM"
$R --volta; cmp "$ENVM" "$S/m0"
printf 'MQTT_HOST=x\n' > "$ENVM"; if $R 2>/dev/null; then echo "devia ter parado"; exit 1; fi; [ "$(tr -d '\r' < "$SENHAS")" = "u:HASH" ]
echo "instalador ok"
