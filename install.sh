#!/usr/bin/env bash
# =====================================================================================
#  Caixinha multimidia - instalador para Proxmox VE 8/9
#
#  Cria um container LXC com a caixinha, desenhando direto na saida de video de uma GPU do host
#  (ou so numa tela virtual, vista pelo Moonlight), com som, Bluetooth e USB escolhidos por menus.
#
#  Uso (como root no host Proxmox):
#     bash <(curl -fsSL https://raw.githubusercontent.com/JeanMB2003/caixinha-multimidia/main/install.sh)
#     ./install.sh                      (de dentro do repositorio clonado)
#
#  Modos:
#     ./install.sh                      instala (perguntas)
#     ./install.sh --simular            faz todas as perguntas e mostra o que faria, sem mudar nada
#     ./install.sh --atualizar <id>     recopia o programa da caixinha <id> e reinicia a interface
#     ./install.sh --desinstalar <id>   apaga o container <id> e as pecas da caixinha no host
#
#  Sem perguntas: defina as respostas em variaveis (ver instalador/perguntas.sh), ex.:
#     CT_ID=120 GPU=nenhuma SOM=nenhum BT=nao USB=nao OPCIONAIS="sunshine" CONFIRMA=sim ./install.sh
# =====================================================================================
set -Eeuo pipefail

REPO=${CAIXINHA_REPO:-https://github.com/JeanMB2003/caixinha-multimidia}
RAMO=${CAIXINHA_RAMO:-main}

# Veio pelo curl (bash <(curl ...)): nao ha o resto do repositorio ao lado -> baixa e continua de la
AQUI=$(cd "$(dirname "${BASH_SOURCE[0]}")" 2>/dev/null && pwd || echo /nenhum)
if [ ! -f "$AQUI/instalador/comum.sh" ]; then
  command -v curl >/dev/null || { echo "Falta o curl: apt install curl"; exit 1; }
  TMP=$(mktemp -d /tmp/caixinha-instalador.XXXXXX)
  echo "Baixando a caixinha ($REPO, ramo $RAMO)..."
  curl -fsSL "$REPO/archive/refs/heads/$RAMO.tar.gz" | tar xz -C "$TMP" --strip-components=1
  exec bash "$TMP/install.sh" "$@"
fi

RAIZ=$AQUI
# shellcheck source=instalador/comum.sh
. "$RAIZ/instalador/comum.sh"
. "$RAIZ/instalador/perguntas.sh"
. "$RAIZ/instalador/host.sh"
. "$RAIZ/instalador/container.sh"

MODO=instalar
case "${1:-}" in
  --simular)     SIMULAR=1 ;;
  --atualizar)   MODO=atualizar; CT_ID=${2:-}; [ -n "$CT_ID" ] || morre "uso: $0 --atualizar <id do container>" ;;
  --desinstalar) MODO=desinstalar; CT_ID=${2:-}; [ -n "$CT_ID" ] || morre "uso: $0 --desinstalar <id do container>" ;;
  -h|--ajuda|--help) sed -n '2,20p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
  "") ;;
  *) morre "opcao desconhecida: $1 (veja $0 --ajuda)" ;;
esac

confere_host

case $MODO in
  instalar)
    titulo "Caixinha multimidia - instalacao"
    pergunta_tudo
    mostra_resumo
    confirma_ou_sai
    instala_host
    cria_container
    instala_no_container
    final
    ;;
  atualizar)
    carrega_respostas "$CT_ID"
    instala_host_scripts
    atualiza_container
    ;;
  desinstalar)
    desinstala "$CT_ID"
    ;;
esac
