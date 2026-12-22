#!/bin/sh
# gera logo.qsb (pacote qt6-shader-baker do Debian); $QSB escolhe outro caminho para o qsb
cd "$(dirname "$0")" && cat cabeca.frag logo.glsl pe.frag > /tmp/logo.frag && "${QSB:-/usr/lib/qt6/bin/qsb}" --glsl "300 es,330" -O -o logo.qsb /tmp/logo.frag || "${QSB:-/usr/lib/qt6/bin/qsb}" --glsl "300 es,330" -o logo.qsb /tmp/logo.frag
