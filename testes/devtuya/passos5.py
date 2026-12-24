"""As duas telas novas juntas: Tuya Local, app Quiron com um servico de mentira, volta ao Tuya Local, e o servico cai."""
import json, os, socket, threading, time
R = os.environ["XDG_RUNTIME_DIR"]
E = {"pecas": dict.fromkeys(("ouvir", "entender", "pensar", "tela", "falar", "luzes"), True), "modelo": "", "guardou": [0], "luzes": [],
     "quem": {"nome": "Quíron", "jeito": "calmo e direto", "faz": "", "regras": ""},
     "tropecos": [{"frase": "liga o negócio lá", "motivo": "não entendi", "origem": "voz", "hora": 1766500000}],
     "pedidos": [{"id": 1, "texto": "acende a luz da cozinha", "fase": "pronto", "resposta": "Acendi a luz da cozinha.", "ensaio": True, "hora": 1766500000, "tempos": {"pensar": 900},
                  "via": "regra", "feito": [{"nome": "luz", "args": {"nome": "Cozinha", "ligar": True}, "ok": True, "ensaio": True}]}]}
cs = []
def servico():
    p = socket.socket(socket.AF_UNIX); p.bind(R + "/quiron.sock"); p.listen(); cs.append(p)
    while True:
        try: c = p.accept()[0]
        except OSError: return
        cs.append(c); c.sendall((json.dumps({"estado": E}) + "\n").encode())
def abrir(app):
    def f():
        s = socket.socket(socket.AF_UNIX); s.connect(R + "/caixinha2.sock"); s.sendall(b"faz abrir " + app.encode()); s.settimeout(5); s.recv(200)
    threading.Thread(target=f, daemon=True).start()
def passos(r):
    threading.Thread(target=servico, daemon=True).start(); tuya = r.dv
    yield 1.5
    r.toca("Lâmpada do quarto"); yield 1; r.tela("ap")
    abrir("devquiron"); yield 4
    pq = next((x for x in r.todos(r.win.contentItem()) if x.property("rascunho") is not None and x.property("ensaio") is not None), None)
    r.v("o app Quiron abriu", pq is not None)
    if pq is None: return
    r.dv = pq
    r.tem("Acendi a luz da cozinha."); r.tem("Pronto"); r.foto("70-quiron-conversa")
    for t, tem in (("Quem é", "Instruções"), ("Como está", "Tudo funcionando")):
        r.toca(t); yield .9
        r.tem(tem); r.foto("71-quiron-" + pq.property("pagina"))
    r.tem("liga o negócio lá")
    abrir("devtuya"); yield 3
    r.dv = None; achou = r.acha(); r.v("voltou ao Tuya Local", achou and r.dv.isVisible())
    if not achou: return
    r.v("a pagina ainda responde", r.dv.property("tela") in ("ap", "lista"), r.dv.property("tela")); r.foto("72-tuya-de-volta")
    if r.dv.property("tela") == "ap": r.dv.setProperty("pagina", "lista"); yield .8
    r.toca("Câmera da rua"); yield 2.5
    r.tela("cam"); r.foto("73-tuya-camera")
    abrir("devquiron"); yield 3
    pq = next((x for x in r.todos(r.win.contentItem()) if x.property("rascunho") is not None and x.property("ensaio") is not None), None); r.v("o Quiron abriu de novo", pq is not None)
    if pq is None: return
    r.dv = pq
    for c in cs:
        try: c.shutdown(socket.SHUT_RDWR)
        except OSError: pass
        c.close()
    os.unlink(R + "/quiron.sock"); yield 5
    r.tem("O Quíron está fora do ar"); r.foto("74-quiron-fora")
