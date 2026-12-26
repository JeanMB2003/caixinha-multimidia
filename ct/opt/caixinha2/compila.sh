#!/bin/sh
# gera libtela.so (precisa de g++ qt6-base-dev qt6-declarative-dev qt6-wayland-dev qt6-wayland-private-dev qt6-base-private-dev qt6-multimedia-dev libgstreamer1.0-dev libgstreamer-plugins-base1.0-dev)
cd "$(dirname "$0")" && I=/usr/include/x86_64-linux-gnu/qt6 && T=$(mktemp -d) && trap 'rm -rf "$T"' EXIT || exit 1
V=$(ls $I/QtWaylandCompositor | grep "^6"); for m in Core Gui WaylandGlobal WaylandCompositor; do F="$F -I$I/Qt$m/$V -I$I/Qt$m/$V/Qt$m"; done
for m in Core Gui Qml Quick Network WaylandCompositor Multimedia OpenGL; do F="$F -I$I/Qt$m"; L="$L -lQt6$m"; done
G="gio-2.0 gstreamer-1.0 gstreamer-app-1.0 gstreamer-video-1.0"; F="-fPIC -O2 -std=c++17 -I$I $F -I$T $(pkg-config --cflags $G)"
/usr/lib/qt6/libexec/moc nativo.cpp -o "$T/nativo.moc" || exit 1
g++ $F -c tela.cpp -o "$T/a.o" & A=$!
g++ $F -c atalhos.cpp -o "$T/c.o" & C=$!
g++ $F -c cor_tela.cpp -o "$T/d.o" & D=$!
g++ $F -c passa.cpp -o "$T/e.o" & E=$!
g++ $F -c nativo.cpp -o "$T/b.o" && wait $A && wait $C && wait $D && wait $E && g++ -shared "$T/a.o" "$T/b.o" "$T/c.o" "$T/d.o" "$T/e.o" -o "$T/l.so" $L $(pkg-config --libs $G xkbcommon) && mv "$T/l.so" libtela.so && chmod 755 libtela.so
