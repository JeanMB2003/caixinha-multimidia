#!/bin/sh
# gera libmonitor.so (monitor ligado com a interface aberta). Separada da libtela.so: se falhar, a interface so fica sem isso.
# Os testes passam outra fonte e outro destino. Precisa ser refeita quando o Qt muda de versao. Pacotes: qt6-base-private-dev libdrm-dev libgbm-dev
cd "$(dirname "$0")" && I=/usr/include/x86_64-linux-gnu/qt6 && T=$(mktemp -d) && trap 'rm -rf "$T"' EXIT || exit 1
V=$(ls $I/QtKmsSupport | grep "^6")
for m in Core Gui KmsSupport EglFSDeviceIntegration EglFsKmsSupport EglFsKmsGbmSupport; do F="$F -I$I/Qt$m -I$I/Qt$m/$V -I$I/Qt$m/$V/Qt$m"; done
g++ -fPIC -O2 -std=c++17 -Wall -I$I $F -I$(qmake6 -query QT_HOST_DATA)/mkspecs/linux-g++ $(pkg-config --cflags libdrm gbm egl) -shared "${1:-monitor_vivo.cpp}" -o "$T/m.so" -Wl,--no-undefined -Wl,--exclude-libs,ALL \
    -lQt6KmsSupport -lQt6EglFsKmsGbmSupport -lQt6EglFsKmsSupport -lQt6EglFSDeviceIntegration -lQt6Gui -lQt6Core $(pkg-config --libs libdrm gbm egl) -lpthread && mv "$T/m.so" "${2:-libmonitor.so}" && chmod 755 "${2:-libmonitor.so}"
