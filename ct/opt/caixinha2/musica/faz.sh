#!/bin/sh
# gera libespectro.so (so precisa do gcc)
cd "$(dirname "$0")" && gcc -O3 -ffast-math -fPIC -shared espectro.c -o l.so -lm && mv l.so libespectro.so && chmod 755 libespectro.so
