#!/bin/sh
# Leva o codigo e as provas para uma pasta de teste do conteiner e roda: sem nada = pedidos; "microfone" = a voz inteira; "motor" = mudar luzes no motor da casa com o Quiron no ar. Nao mexe em nada instalado
: "${PROXMOX:?diga o endereco do Proxmox: PROXMOX=... sh leva.sh}"
cd "$(dirname "$0")/../.." || exit 1
tar czf - ct/opt/quiron ct/opt/voz testes/quiron | ssh -o BatchMode=yes "root@$PROXMOX" "pct exec 113 -- sh -c 'rm -rf /opt/cx2quiron/ct /opt/cx2quiron/testes /opt/cx2quiron/lva; mkdir -p /opt/cx2quiron; tar xzf - --no-same-owner -C /opt/cx2quiron'" || exit 1
COPIA=; [ "$1" = microfone ] && COPIA=QUIRON_LVA_COPIA=/opt/cx2quiron/lva
um() { py=$1; shift; ssh -o BatchMode=yes "root@$PROXMOX" "pct exec 113 -- runuser -u som -- env PYTHONUTF8=1 $COPIA nice timeout ${LIMITE:-75} $py -B /opt/cx2quiron/testes/quiron/$*" 2>&1; echo "saiu com $?"; }
if [ "$1" = motor ]; then
    tar czf - ct/opt/dispositivos testes/dispositivos | ssh -o BatchMode=yes "root@$PROXMOX" "pct exec 113 -- sh -c 'cd /opt/cx2quiron && tar xzf - --no-same-owner && m=/opt/cx2quiron/motor && rm -rf \$m && mkdir \$m && cp ct/opt/dispositivos/*.py ct/opt/dispositivos/catalogo.json testes/dispositivos/falso.py \$m && ln -s /opt/dispositivos/libs \$m/libs && sed -i -E \"s,/tmp/disp,\$m,g; s/\\b16(6[67][0-9]|700)\\b/37\\1/g\" \$m/falso.py && chown -R som \$m'" || exit 1
    um python3 motor_ao_vivo.py /opt/cx2quiron/motor 37700; exit
fi
if [ "$1" = microfone ]; then      # o programa de voz com os remendos deste codigo, numa copia: o de verdade nao muda
    ssh -o BatchMode=yes "root@$PROXMOX" "pct exec 113 -- sh -c 'c=/opt/cx2quiron; mkdir \$c/lva && cd /opt/voz/lva && cp -r linux_voice_assistant tests sounds \$c/lva && sed \"s,/opt/voz/,\$c/ct/opt/voz/,; s,\$c/ct/opt/voz/lva/,\$c/lva/,\" \$c/ct/opt/voz/remendo.py > \$c/remendo.py && grep -c \$c/lva/linux \$c/remendo.py && python3 -B \$c/remendo.py'" || exit 1
fi
t=$(mktemp -d); V=/opt/voz/lva/.venv/bin/python
# as que usam a IA vao uma depois da outra: ela atende um pedido por vez e os tempos sairiam errados
um python3 ponta_a_ponta.py > "$t/1" &
{ [ "$1" = microfone ] || LIMITE=115 um python3 ponta_a_ponta.py ia > "$t/2"; } &
{ [ "$1" != microfone ] || { um $V microfone.py detector > "$t/3"; um $V microfone.py conversas > "$t/4"; um $V microfone.py falhas > "$t/5"; um $V microfone.py ativacao > "$t/6"; LIMITE=175 um $V microfone.py avisos > "$t/7"; }; } &
wait; for x in "$t"/*; do echo "== $x"; cat "$x"; done
