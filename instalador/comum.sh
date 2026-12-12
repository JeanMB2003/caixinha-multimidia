# comum.sh - utilidades do instalador: mensagens, menus (whiptail), modo simular, respostas salvas.
# shellcheck shell=bash

SIMULAR=${SIMULAR:-0}
LOG=/var/log/caixinha-instalador.log
RESPOSTAS_DIR=/etc/caixinha/instalacoes

if [ -t 1 ]; then C_OK=$'\e[32m'; C_AV=$'\e[33m'; C_ER=$'\e[31m'; C_TI=$'\e[1;36m'; C_0=$'\e[0m'
else C_OK=; C_AV=; C_ER=; C_TI=; C_0=; fi

titulo() { echo; echo "${C_TI}== $* ==${C_0}"; }
msg()    { echo "${C_OK}*${C_0} $*"; echo "$(date '+%F %T') $*" >> "$LOG" 2>/dev/null || true; }
aviso()  { echo "${C_AV}!${C_0} $*"; echo "$(date '+%F %T') AVISO $*" >> "$LOG" 2>/dev/null || true; }
morre()  { echo "${C_ER}ERRO:${C_0} $*" >&2; echo "$(date '+%F %T') ERRO $*" >> "$LOG" 2>/dev/null || true; exit 1; }
trap 'morre "falhou na linha $LINENO: $BASH_COMMAND (detalhes em $LOG)"' ERR

# faz "$@" de verdade, ou so mostra no modo simular
faz() {
  if [ "$SIMULAR" = 1 ]; then echo "   [simular] $*"; return 0; fi
  echo "$(date '+%F %T') \$ $*" >> "$LOG"
  "$@" >> "$LOG" 2>&1
}
# grava um arquivo (conteudo no stdin), ou so mostra no modo simular
grava() {  # grava <arquivo> [modo]
  local destino=$1 modo=${2:-644}
  if [ "$SIMULAR" = 1 ]; then echo "   [simular] gravaria $destino:"; sed 's/^/      | /'; return 0; fi
  mkdir -p "$(dirname "$destino")"
  cat > "$destino"; chmod "$modo" "$destino"
  echo "$(date '+%F %T') gravou $destino" >> "$LOG"
}

# ---------------------------------------------------------------- menus
# Cada pergunta usa a variavel ja definida (respostas prontas / reinstalacao) e so abre o menu se ela faltar.
_w() { whiptail --backtitle "Caixinha multimidia" "$@" 3>&1 1>&2 2>&3; }

pergunta_texto() {  # pergunta_texto VAR "Titulo" "Texto" "padrao"
  local var=$1; [ -n "${!var:-}" ] && return 0
  local r; r=$(_w --title "$2" --inputbox "$3" 12 72 "$4") || morre "instalacao cancelada"
  printf -v "$var" '%s' "$r"
}
pergunta_menu() {   # pergunta_menu VAR "Titulo" "Texto" chave1 "descricao1" chave2 "descricao2" ...
  local var=$1 tit=$2 txt=$3; shift 3; [ -n "${!var:-}" ] && return 0
  local n=$(( $# / 2 )); [ $n -gt 12 ] && n=12
  local r; r=$(_w --title "$tit" --menu "$txt" $(( n + 11 )) 78 $n "$@") || morre "instalacao cancelada"
  printf -v "$var" '%s' "$r"
}
pergunta_lista() {  # pergunta_lista VAR "Titulo" "Texto" chave1 "descr1" ON/OFF ...  -> chaves separadas por espaco
  local var=$1 tit=$2 txt=$3; shift 3; [ -n "${!var+x}" ] && [ "${!var}" != "?" ] && return 0
  local n=$(( $# / 3 )); [ $n -gt 12 ] && n=12
  local r; r=$(_w --title "$tit" --separate-output --checklist "$txt" $(( n + 11 )) 78 $n "$@") || morre "instalacao cancelada"
  printf -v "$var" '%s' "$(echo "$r" | tr '\n' ' ' | sed 's/ *$//')"
}
pergunta_sim() {    # pergunta_sim VAR "Titulo" "Texto" [sim|nao padrao]   -> VAR=sim|nao
  local var=$1; [ -n "${!var:-}" ] && return 0
  local def=() ; [ "${4:-sim}" = nao ] && def=(--defaultno)
  if _w --title "$2" "${def[@]}" --yes-button "Sim" --no-button "Nao" --yesno "$3" 12 72; then printf -v "$var" sim
  else printf -v "$var" nao; fi
}

# ---------------------------------------------------------------- respostas salvas (/etc/caixinha/instalacoes/<id>.conf)
CAMPOS="CT_ID HOSTN STORAGE TEMPLATE_STORAGE DISCO RAM CORES BRIDGE REDE IP GW ONBOOT GPU GPU_TIPO GPU_PCI SAIDA ORIENTACAO GRUPO SOM SOM_NOME BT USB USB_PORTAS OPCIONAIS NVIDIA_VERSAO"
salva_respostas() {
  local f="$RESPOSTAS_DIR/$CT_ID.conf" c
  { echo "# respostas do install.sh da caixinha ($(date '+%F %T'))"
    for c in $CAMPOS; do printf '%s=%q\n' "$c" "${!c:-}"; done; } | grava "$f" 600
}
carrega_respostas() {
  local f="$RESPOSTAS_DIR/$1.conf"
  [ -r "$f" ] || morre "nao achei $f (a caixinha $1 foi instalada por este instalador?)"
  # shellcheck disable=SC1090
  . "$f"
}
tem() { case " $OPCIONAIS " in *" $1 "*) return 0 ;; esac; return 1; }

# ---------------------------------------------------------------- conferencias do host
confere_host() {
  [ "$(id -u)" = 0 ] || morre "rode como root no host Proxmox"
  command -v pveversion >/dev/null && command -v pct >/dev/null || morre "isto precisa rodar no host Proxmox VE (nao achei pveversion/pct)"
  local v; v=$(pveversion | sed -n 's#^pve-manager/\([0-9]*\).*#\1#p')
  case "$v" in 8|9) ;; *) aviso "Proxmox VE $v nao foi testado (testado no 9; o 8 deve funcionar)" ;; esac
  for p in whiptail curl python3 lspci udevadm; do  # (necessarios ate para perguntar: instala mesmo no --simular)
    command -v $p >/dev/null || { msg "instalando $p no host"; apt-get install -y "$( [ $p = lspci ] && echo pciutils || echo $p )" >/dev/null; }
  done
  mkdir -p "$(dirname "$LOG")"; touch "$LOG" 2>/dev/null || true
  # internet (os pacotes e os opcionais sao baixados)
  curl -fsS -m 10 -o /dev/null https://deb.debian.org/ 2>/dev/null || aviso "sem acesso a deb.debian.org: a instalacao vai precisar de internet"
}

# ultima versao de um projeto no GitHub -> URL do arquivo cujo nome bate com a expressao
url_github() {  # url_github dono/projeto 'regex do nome'
  curl -fsSL "https://api.github.com/repos/$1/releases/latest" | python3 -c '
import json, re, sys
d = json.load(sys.stdin)
for a in d.get("assets", []):
    if re.search(sys.argv[1], a["name"]):
        print(a["browser_download_url"]); break' "$2"
}
