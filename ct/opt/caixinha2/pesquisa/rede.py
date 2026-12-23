"""O que a busca pergunta para fora: sugestoes do Google e do YouTube, e a lista de videos."""
import json
import re
import urllib.parse
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0 Safari/537.36", "Accept-Language": "pt-BR,pt;q=0.9"}


def _pega(u, prazo):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=prazo) as r:
        return r.read().decode(r.headers.get_content_charset() or "utf8", "replace")


def sugestoes(q, yt=False):
    u = "https://suggestqueries.google.com/complete/search?client=chrome&hl=pt-BR&gl=br&q=" + urllib.parse.quote(q) + ("&ds=yt" if yt else "")
    r = json.loads(_pega(u, 4))
    tipos = (r[4] if len(r) > 4 else {}).get("google:suggesttype", [])
    return [s for i, s in enumerate(r[1]) if not (i < len(tipos) and tipos[i] == "NAVIGATION")][:8]


def _todos(o, nome):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == nome:
                yield v
            else:
                yield from _todos(v, nome)
    elif isinstance(o, list):
        for v in o:
            yield from _todos(v, nome)


def _junta(o):
    return "".join(x.get("text", "") for x in (o or {}).get("runs", [])) or (o or {}).get("simpleText", "")


def videos(q, quantos=16):
    t = _pega("https://www.youtube.com/results?hl=pt-BR&gl=BR&search_query=" + urllib.parse.quote(q), 10)
    m = re.search(r"ytInitialData\s*=\s*(\{.*?\});\s*</script>", t, re.S)
    l, ja = [], set()
    for v in _todos(json.loads(m.group(1)) if m else {}, "videoRenderer"):
        i = v.get("videoId")
        if not i or i in ja or not re.fullmatch(r"[\w-]{6,20}", i):
            continue
        ja.add(i)
        l.append({"id": i, "t": _junta(v.get("title")), "dur": _junta(v.get("lengthText")) or "ao vivo",
                  "sub": " · ".join(x for x in (_junta(v.get("ownerText")), _junta(v.get("shortViewCountText"))) if x), "capa": f"https://i.ytimg.com/vi/{i}/mqdefault.jpg"})
        if len(l) >= quantos:
            break
    return l
