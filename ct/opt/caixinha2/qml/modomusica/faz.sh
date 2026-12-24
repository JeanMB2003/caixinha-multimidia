#!/bin/sh
# gera os .qsb (pacote qt6-shader-baker do Debian); $QSB escolhe outro caminho para o qsb
cd "$(dirname "$0")" && Q="${QSB:-/usr/lib/qt6/bin/qsb}" && T=$(mktemp -d) && trap 'rm -rf "$T"' EXIT && cat cabeca.frag cenas.glsl > "$T/cenas.frag" && cp som.frag historia.frag "$T/" || exit 1
for n in cenas som historia; do "$Q" --glsl "300 es,330" -O -o $n.qsb "$T/$n.frag" || "$Q" --glsl "300 es,330" -o $n.qsb "$T/$n.frag" || exit 1; done
