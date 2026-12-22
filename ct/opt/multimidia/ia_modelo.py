"""
ia_modelo - qual modelo do Ollama responde no assistente de voz padrao do Home Assistant.

Usado por Ajustes > Voz > Modelo da IA e pelo app do PC (caixinha-bt/pc.py): os dois mexem no mesmo lugar, o HA.
O assistente preferido aponta para um agente do Ollama; aqui so o campo "model" dele muda. O resto (instrucoes,
ferramentas, contexto) volta para o HA exatamente como o proprio HA mandou no formulario.

Precisa do acesso de administrador em /etc/multimidia/ha-admin.env (o mesmo da troca de voz).
"""
import json
import re
import threading
import urllib.error
import urllib.request

HA_ENV = "/etc/multimidia/ha.env"
ADMIN = "/etc/multimidia/ha-admin.env"
FLUXO = "/api/config/config_entries/subentries/flow"
_trava = threading.Lock()  # caixinha e PC trocando ao mesmo tempo: um de cada vez


class Falha(Exception):
    """Mensagem pronta para mostrar na tela."""


def _env(arq):
    d = {}
    try:
        with open(arq, encoding="utf8") as f:
            for li in f:
                k, _, v = li.strip().partition("=")
                if k and not k.startswith("#"):
                    d[k.strip()] = v.strip().strip('"')
    except OSError:
        pass
    return d


def _acesso():
    url, tok = _env(HA_ENV).get("HA_URL", "").rstrip("/"), _env(ADMIN).get("HA_TOKEN", "")
    if not url:
        raise Falha("Falta conectar o Home Assistant")
    if not tok:
        raise Falha("Falta o acesso de administrador do Home Assistant")
    return url, tok


def _rest(metodo, caminho, dados=None, espera=30):
    url, tok = _acesso()
    r = urllib.request.Request(url + caminho, method=metodo,
                               data=None if dados is None else json.dumps(dados).encode(),
                               headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=espera) as f:
            return json.load(f)
    except urllib.error.HTTPError as e:
        raise Falha("O Home Assistant recusou o acesso" if e.code in (401, 403)
                    else f"O Home Assistant respondeu com erro {e.code}") from None
    except OSError:
        raise Falha("Sem resposta do Home Assistant") from None


def _pergunta(*msgs):
    """Respostas do WebSocket do HA, na ordem das perguntas."""
    import websocket
    url, tok = _acesso()
    try:
        ws = websocket.create_connection(re.sub("^http", "ws", url) + "/api/websocket", timeout=10)
    except Exception:
        raise Falha("Sem resposta do Home Assistant") from None
    try:
        ws.recv()
        ws.send(json.dumps({"type": "auth", "access_token": tok}))
        if json.loads(ws.recv()).get("type") != "auth_ok":
            raise Falha("O Home Assistant recusou o acesso")
        saida = []
        for i, m in enumerate(msgs, 1):
            ws.send(json.dumps({"id": i, **m}))
            while (r := json.loads(ws.recv())).get("id") != i:
                pass
            if not r.get("success"):
                raise Falha((r.get("error") or {}).get("message") or "O Home Assistant recusou")
            saida.append(r.get("result"))
        return saida
    finally:
        ws.close()


def _agente():
    """(assistente, config_entry, subentry) do agente do Ollama no assistente preferido."""
    pipes, ents = _pergunta({"type": "assist_pipeline/pipeline/list"}, {"type": "config/entity_registry/list"})
    ps = pipes.get("pipelines") or []
    p = next((x for x in ps if x["id"] == pipes.get("preferred_pipeline")), ps[0] if ps else None)
    if not p:
        raise Falha("O Home Assistant não tem assistente de voz")
    e = next((x for x in ents if x["entity_id"] == p.get("conversation_engine")), None)
    if not e or e.get("platform") != "ollama" or not e.get("config_subentry_id"):
        raise Falha("O assistente padrão não usa o Ollama")
    return p["name"], e["config_entry_id"], e["config_subentry_id"]


def _abre():
    nome, entrada, sub = _agente()
    f = _rest("POST", FLUXO, {"handler": [entrada, "conversation"], "subentry_id": sub, "show_advanced_options": True})
    if f.get("type") != "form" or not any(c.get("name") == "model" for c in f.get("data_schema") or []):
        _cancela(f)
        raise Falha("O Home Assistant não abriu a edição do modelo")
    return nome, f


def _cancela(f):
    if f.get("flow_id") and f.get("type") not in ("abort", "create_entry"):
        try:
            _rest("DELETE", f"{FLUXO}/{f['flow_id']}")
        except Falha:
            pass


def _valor(c):
    """(tem, valor) de um campo do formulario como esta salvo hoje."""
    d = c.get("description") or {}
    if "suggested_value" in d:
        return d["suggested_value"] is not None, d["suggested_value"]
    return "default" in c, c.get("default")


def _resumo(nome, f):
    c = next(c for c in f["data_schema"] if c.get("name") == "model")
    ops = c["selector"]["select"]["options"]
    ops = [o if isinstance(o, dict) else {"value": o, "label": o} for o in ops]
    baixados = [o["value"] for o in ops if "(downloaded)" in o["label"]]  # os outros o HA baixaria: varios GB
    atual = _valor(c)[1]
    return {"assistente": nome, "atual": atual, "modelos": baixados or ([atual] if atual else [])}


def estado():
    with _trava:
        nome, f = _abre()
        try:
            return _resumo(nome, f)
        finally:
            _cancela(f)


def troca(modelo):
    """Muda o modelo e confere no HA. Devolve o estado novo."""
    with _trava:
        nome, f = _abre()
        r = _resumo(nome, f)
        if modelo not in r["modelos"]:
            _cancela(f)
            raise Falha("Esse modelo não está baixado no Ollama")
        if modelo == r["atual"]:
            _cancela(f)
            return r
        dados = {c["name"]: v for c in f["data_schema"] for tem, v in [_valor(c)] if tem}
        dados["model"] = modelo
        x = _rest("POST", f"{FLUXO}/{f['flow_id']}", dados, espera=60)
        if x.get("type") != "abort" or "success" not in str(x.get("reason")):
            _cancela(x)
            raise Falha("O Home Assistant não aceitou a troca")
        nome, f = _abre()
        try:
            r = _resumo(nome, f)
            depois = {c["name"]: v for c in f["data_schema"] for tem, v in [_valor(c)] if tem}
        finally:
            _cancela(f)
        if r["atual"] != modelo:
            raise Falha("A troca não ficou salva no Home Assistant")
        mudou = [k for k in set(dados) | set(depois) if dados.get(k) != depois.get(k)]
        if mudou:
            print("ia_modelo: mudou junto:", mudou, flush=True)
        return r
