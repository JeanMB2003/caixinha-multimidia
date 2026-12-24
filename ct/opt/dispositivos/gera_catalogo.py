"""python gera_catalogo.py <pasta custom_components/tuya_local/devices>  ->  catalogo.json {produto: [tipo, arquivos do modelo]}
Os modelos sao do projeto Tuya Local (licenca MIT, em catalogo.LICENCA): https://github.com/make-all/tuya-local"""
import collections
import glob
import json
import os
import re
import sys


def tipo(s):
    ent = [e for e in re.split(r"(?m)^  - entity: ", s)[1:] if not re.search(r"(?m)^    category: ", e)]
    dom = [e.split()[0] for e in ent]
    if "cover" in dom:
        return "cor"
    if dom and set(dom) <= {"switch", "sensor", "binary_sensor", "event", "light"} and "switch" in dom:
        return "tom" if any(re.search(r"(?m)^    class: outlet", e) for e in ent) else "int"
    if "light" in dom and set(dom) <= {"light", "sensor", "binary_sensor", "event"}:
        return "lam"
    return "out"


out = collections.defaultdict(lambda: [collections.Counter(), []])
for f in sorted(glob.glob(os.path.join(sys.argv[1], "*.yaml"))):
    s = open(f, encoding="utf8").read()
    cab, t = re.split(r"(?m)^entities:", s)[0], tipo(s)
    for p in re.findall(r"(?m)^  - id: [\"']?(\w+)", cab):
        out[p][0][t] += 1; out[p][1].append(os.path.basename(f)[:-5])
json.dump({p: [c.most_common(1)[0][0], a] for p, (c, a) in sorted(out.items())}, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "catalogo.json"), "w", encoding="utf8", newline="\n"), separators=(",", ":"))
print(len(out), "produtos")
