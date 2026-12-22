"""YT Music da caixinha: busca, fila e tocar."""
import json
import time
import urllib.request

from .conexoes import conexao

# YT Music: plugin "API Server" (127.0.0.1:26538), o mesmo que a telinha usa
YTM = conexao("YTM_URL", "http://127.0.0.1:26538").rstrip("/")
_ytm_tok = {"v": None}


def ytm(metodo, caminho, dados=None):
    import urllib.error
    for tentativa in (1, 2):
        if not _ytm_tok["v"]:
            req = urllib.request.Request(f"{YTM}/auth/caixinha-bt", method="POST")
            with urllib.request.urlopen(req, timeout=8) as r:
                _ytm_tok["v"] = json.loads(r.read())["accessToken"]
        req = urllib.request.Request(YTM + caminho, method=metodo,
                                     data=json.dumps(dados).encode() if dados is not None else None,
                                     headers={"Authorization": f"Bearer {_ytm_tok['v']}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                corpo = r.read()
                return json.loads(corpo) if corpo else None
        except urllib.error.HTTPError as e:
            if e.code == 401 and tentativa == 1:
                _ytm_tok["v"] = None
                continue
            raise


def ytm_itens(resposta, limite=10):
    """Resposta do YouTube Music -> [{"id", "t", "a"}], musicas antes dos videos (igual a telinha)."""
    itens, vistos = [], set()

    def texto(col):
        return "".join(x.get("text", "") for x in col.get("musicResponsiveListItemFlexColumnRenderer", {})
                       .get("text", {}).get("runs", []))

    def anda(o):
        if isinstance(o, dict):
            r = o.get("musicResponsiveListItemRenderer")
            if r:
                cols = r.get("flexColumns", [])
                vid = (r.get("playlistItemData") or {}).get("videoId")
                for run in (cols[0].get("musicResponsiveListItemFlexColumnRenderer", {}).get("text", {})
                            .get("runs", []) if cols else []):
                    vid = vid or run.get("navigationEndpoint", {}).get("watchEndpoint", {}).get("videoId")
                if vid and vid not in vistos and cols:
                    vistos.add(vid)
                    sub = texto(cols[1]) if len(cols) > 1 else ""
                    musica = sub.startswith(("Música", "Song"))
                    for pre in ("Música • ", "Song • ", "Vídeo • ", "Video • "):
                        sub = sub[len(pre):] if sub.startswith(pre) else sub
                    itens.append({"id": vid, "t": texto(cols[0])[:90], "a": sub[:90], "m": musica})
            for v in o.values():
                anda(v)
        elif isinstance(o, list):
            for v in o:
                anda(v)
    anda(resposta)
    itens.sort(key=lambda x: not x["m"])
    return itens[:limite]


def _fila():
    """[(videoId, tocando)] da fila do YT Music."""
    out = []
    for it in (ytm("GET", "/api/v1/queue") or {}).get("items") or []:
        r = it.get("playlistPanelVideoRenderer") or ((it.get("playlistPanelVideoWrapperRenderer") or {})
                                                     .get("primaryRenderer") or {}).get("playlistPanelVideoRenderer") or {}
        out.append((r.get("videoId"), bool(r.get("selected"))))
    return out


def ytm_tocar(video_id, ja=True):
    """ja=True: toca agora (entra logo depois da atual e vai direto para esse item da fila); False: fim da fila.
    (Antes: inseria e mandava "proxima" depois de 0,6 s - se a fila demorava, tocava outra musica.)"""
    if not ja:
        ytm("POST", "/api/v1/queue", {"videoId": video_id, "insertPosition": "INSERT_AT_END"})
        return
    antes = _fila()
    atual = next((i for i, (_v, sel) in enumerate(antes) if sel), None)
    ytm("POST", "/api/v1/queue", {"videoId": video_id, "insertPosition": "INSERT_AFTER_CURRENT_VIDEO"})
    alvo, fim = None, time.time() + 4
    while time.time() < fim:
        f = _fila()
        # a fila cresceu e o item logo depois da atual e o pedido (so tamanho maior: a fila pode ter repetidas)
        if atual is not None and len(f) > len(antes) and len(f) > atual + 1 and f[atual + 1][0] == video_id:
            alvo = atual + 1
            break
        time.sleep(0.15)
    if alvo is not None:
        ytm("PATCH", "/api/v1/queue", {"index": alvo})
    else:  # fila sem item "tocando" (ex.: vazia): o jeito antigo
        ytm("POST", "/api/v1/next")
    time.sleep(0.3)
    ytm("POST", "/api/v1/play")


def ytm_ir_para(seg, video_id=None, prazo=8.0):
    """Pula para seg segundos. Com video_id: espera o YT Music estar tocando esse video (o pedido feito antes do
    video novo carregar era perdido e ele comecava do zero)."""
    if not seg or seg <= 2:
        return
    fim = time.time() + prazo
    while video_id and time.time() < fim:
        s = ytm("GET", "/api/v1/song") or {}
        # acabou de comecar (se ja era a mesma musica, a copia antiga - no meio - nao conta)
        if s.get("videoId") == video_id and not s.get("isPaused") and (s.get("songDuration") or 0) > 0 \
                and (s.get("elapsedSeconds") or 0) <= 4:
            break
        time.sleep(0.3)
    time.sleep(0.3)
    ytm("POST", "/api/v1/seek-to", {"seconds": int(seg)})
