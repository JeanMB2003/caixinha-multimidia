#!/bin/sh
# Bibliotecas do motor, na pasta dele (nao mexe no Python do sistema). Versoes e conteudo conferidos.
set -e
cd "$(dirname "$0")"; t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
pega() { python3 - "$1" "$2" "$3" "$t" <<'Q'
import hashlib, json, sys, urllib.request, zipfile
n, v, h, t = sys.argv[1:]
u = next(x["url"] for x in json.load(urllib.request.urlopen(f"https://pypi.org/pypi/{n}/{v}/json", timeout=30))["urls"] if x["digests"]["sha256"] == h)
d = urllib.request.urlopen(u, timeout=60).read()
assert hashlib.sha256(d).hexdigest() == h, n
open(f"{t}/{n}.whl", "wb").write(d); zipfile.ZipFile(f"{t}/{n}.whl").extractall(f"{t}/libs")
Q
}
pega tinytuya 1.22.0 2aa495df4363dc3bf7c838a8597a508a88687e13c4b350a8a121c75bdcc2aa4b
pega tuya-device-sharing-sdk 0.2.15 415ef070c7b6059f9df97b0f89462d5834af99115f2c6a548c888658cf23e420
pega paho-mqtt 2.2.0 3243630f7c2b05f71d1de8c6f59865eb04d3a59ae8c866e92377faed6753db4d
pega colorama 0.4.6 4f1d9991f5acc0ca119f9d443620b77f9d6b33703e51011c16baf57afb285fc6
rm -rf libs; cp -r "$t/libs" libs; chmod -R a+rX libs; echo bibliotecas prontas
