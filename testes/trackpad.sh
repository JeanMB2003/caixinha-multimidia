#!/bin/bash
# O app Trackpad com dedos de mentira, na interface de verdade e em duas telas virtuais. Mesmo uso, copia e limite de memoria do duas_telas.sh:
#   bash testes/trackpad.sh pasta-do-codigo pasta-das-fotos       (PARTES=anda,app,teclado,aqui,pc,sai escolhe pedacos)
A=$(cd "$(dirname "$0")" && pwd); P=$(mktemp -d); trap 'rm -rf "$P"' EXIT
cp "$A/duas_telas.sh" "$A/duas_telas.html" "$P/"; cp "$A/trackpad_dedo.cpp" "$P/duas_telas_dedo.cpp"
python3 - "$A" "$P" <<'V'
import sys
s, t = open(sys.argv[1] + "/duas_telas.py").read(), open(sys.argv[1] + "/trackpad.py").read()
m = "\nabre = painel.segunda.abre\n"      # daqui para baixo e a partida; os passos do trackpad entram antes dela
assert s.count(m) == 1
open(sys.argv[2] + "/duas_telas.py", "w").write(s.replace(m, "\n" + t + "\n" + m))
V
sed -i "s,^GIRO=270,GIRO=${GIRO:-270}," "$P/duas_telas.sh"      # GIRO=0 PARTES=anda,deitada: a Caixinha na horizontal
# o motor e o mesmo do duas_telas.sh: se ele ja foi compilado, compila so os dedos. Compilar tambem dentro do limite de memoria
h() { cat "$1"/caixinha2/*.cpp "$2" | md5sum | cut -c1-12; }; V=/tmp/cxduas-lib-$(h "$1" "$A/duas_telas_dedo.cpp"); N=/tmp/cxduas-lib-$(h "$1" "$A/trackpad_dedo.cpp")
if [ ! -f $N/dedo.so ] && [ -f $V/libtela.so ]; then
    # a mesma trava do duas_telas.sh, so enquanto compila: ele pega a dele logo depois, e com esta ainda presa recusaria sempre
    exec 9> /run/cx2-prova.trava; flock -n 9 || { echo "outra prova esta rodando: espere"; exit 9; }
    awk '{exit $1 > 6}' /proc/loadavg || { echo "carga alta: espere"; exit 9; }
    mkdir -p $N; I=/usr/include/x86_64-linux-gnu/qt6; W=$(ls $I/QtGui | grep "^6")
    systemd-run --scope -q -p MemoryMax=1500M -p MemorySwapMax=0 -p CPUQuota=200% g++ -fPIC -shared -std=c++17 -I$I -I$I/QtCore -I$I/QtGui -I$I/QtCore/$W -I$I/QtCore/$W/QtCore -I$I/QtGui/$W -I$I/QtGui/$W/QtGui "$A/trackpad_dedo.cpp" -o $N/dedo.so -lQt6Gui -lQt6Core && cp $V/libtela.so $N/ || { rm -rf $N; exit 1; }
    exec 9>&-; fi
systemd-run --scope -q -p MemoryMax=1500M -p MemorySwapMax=0 -p CPUQuota=200% bash "$P/duas_telas.sh" "$@"
