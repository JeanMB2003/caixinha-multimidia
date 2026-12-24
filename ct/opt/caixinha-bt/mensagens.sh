#!/bin/sh
# Liga o servidor de mensagens (mosquitto) na caixinha com o mesmo usuario e senha que ja estao em mqtt.env. Roda como root.
# Nao mostra a senha nem a passa na linha de comando.   mensagens.sh          prepara e liga
#                                                      mensagens.sh --aqui   a caixinha passa a usar este (copia em mqtt.env.antes)
#                                                      mensagens.sh --volta  devolve o endereco de antes
set -eu
ENVM=${ENVM:-/etc/caixinha/mqtt.env}; SENHAS=${SENHAS:-/etc/mosquitto/senhas}
troca() { grep -v '^MQTT_HOST=' "$ENVM" > "$ENVM.novo"; echo "MQTT_HOST=$1" >> "$ENVM.novo"; cat "$ENVM.novo" > "$ENVM"; rm -f "$ENVM.novo"; }
umask 077
case "${1:-}" in
--aqui) [ -e "$ENVM.antes" ] || cp -p "$ENVM" "$ENVM.antes"; troca 127.0.0.1; echo "a caixinha usa o servidor daqui" ;;
--volta) [ -e "$ENVM.antes" ] || { echo "nao ha copia"; exit 1; }; cat "$ENVM.antes" > "$ENVM"; echo "voltou ao de antes" ;;
"") command -v mosquitto_passwd >/dev/null || { echo "falta instalar o mosquitto"; exit 1; }
    python3 - "$ENVM" > "$SENHAS.novo" <<'P'
import sys
e = {k.strip(): v.strip().strip('"').strip("'") for k, _, v in (l.partition("=") for l in open(sys.argv[1], encoding="utf8") if not l.startswith("#"))}
if not e.get("MQTT_USER") or not e.get("MQTT_PASS") or ":" in e["MQTT_USER"]:
    sys.exit("mqtt.env sem usuario ou senha")
print(e["MQTT_USER"] + ":" + e["MQTT_PASS"])
P
    mosquitto_passwd -U "$SENHAS.novo"
    chown mosquitto: "$SENHAS.novo"; chmod 600 "$SENHAS.novo"; mv "$SENHAS.novo" "$SENHAS"
    systemctl enable -q mosquitto; systemctl restart mosquitto; systemctl is-active mosquitto ;;
*) echo "uso: mensagens.sh [--aqui|--volta]"; exit 2 ;;
esac
