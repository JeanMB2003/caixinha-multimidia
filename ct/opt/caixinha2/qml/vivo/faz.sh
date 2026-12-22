#!/bin/sh
# gera vivo.qsb (pacote qt6-shader-baker do Debian); $QSB escolhe outro caminho para o qsb
cd "$(dirname "$0")" && cat cabeca.frag vivo.glsl pe.frag > /tmp/vivo.frag && "${QSB:-/usr/lib/qt6/bin/qsb}" --glsl "300 es,330" -O -o vivo.qsb /tmp/vivo.frag || "${QSB:-/usr/lib/qt6/bin/qsb}" --glsl "300 es,330" -o vivo.qsb /tmp/vivo.frag
