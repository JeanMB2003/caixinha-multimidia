"""O resto da Casa unida: substituir e desfazer, cadastro ja aberto no computador, posicoes da camera, avisos do motor caido e a central."""
import json, os, socket, threading
APP = "casa"; M = os.environ["CXM"]
MARCA = lambda x: x.property("solta") is True and x.property("mg") is not None
V = lambda x: x.toVariant() if hasattr(x, "toVariant") else x


def motor(**k):
    """Outro lugar da casa falando com o motor, como o app do Windows."""
    s = socket.socket(socket.AF_UNIX); s.connect(os.environ["DISP_SOQUETE"]); s.makefile().readline(); s.sendall((json.dumps(k) + "\n").encode()); return s


def passos(r):
    from PySide6.QtCore import QEvent, QPointF, Qt
    open(M + "/novos", "w").close(); os.path.exists(M + "/escaneou") and os.remove(M + "/escaneou"); yield 6
    pn = next(x for x in r.vistos() if x.property("arruma") is not None and x.property("acesas") is not None)
    dev = next(x for x in r.todos(pn) if x.property("telas") is not None and x.property("pagina") is not None)
    def tela(t): r.v("tela " + (t or "da lista"), dev.property("tela") == t, (dev.property("tela"), r.textos()[:12]))
    # o PC esta adicionando
    s = motor(faz="qr", codigo="certo123"); yield 1.5
    tela(""); r.toca("Adicionar"); yield .8
    tela("ocupado"); r.foto("v01-ocupado"); r.toca("Voltar para a Casa"); yield .6
    tela(""); r.toca("Adicionar"); yield .7
    r.toca("Começar aqui"); yield .5
    r.v("um toque nao toma o lugar", bool(dev.property("ocupado"))); r.toca("Toque de novo"); yield 1.2
    tela("entra"); r.toca("arrow_back"); yield .7
    tela(""); s.close()
    # substituir pela Casa, e desfazer
    r.ap("id-inter-tres1", "aparece"); r.ap("id-lampada-002", "aparece"); open(M + "/escaneou", "w").close()
    x = r.item("Lavanderia", 1) if r.textos().count("Lavanderia") > 1 else r.item("Lavanderia"); r.clica(x, segura=True); yield .9
    r.dedo(QEvent.MouseButtonRelease, x.mapToScene(QPointF(2, 2)), Qt.NoButton); yield .5
    r.toca("settings"); yield .6
    r.toca("Substituir por outro"); yield .8
    tela("troca"); r.escreve(0, "certo123"); yield .2
    r.toca("Mostrar o QR"); yield 4
    tela("escolhe"); r.toca("Interruptor novo"); yield .4
    r.foto("v02-escolhe"); r.toca("Continuar"); yield 2.5
    tela("confere"); r.foto("v03-confere"); r.toca("Trocar"); yield 1.6
    tela("trocado"); r.foto("v04-trocado"); r.toca("Desfazer"); yield 1.6
    r.v("desfez", not any(a.get("trocado") for a in V(dev.property("meus"))), dev.property("tela"))
    for _ in range(4):
        if dev.property("tela") == "": break
        r.toca("arrow_back"); yield .6
    tela("")
    # camera: posicoes dentro da Casa
    r.toca("Câmera da rua"); yield 2.5
    tela("cam"); r.tem("Holofote"); r.foto("v05-camera"); r.toca("Nova"); yield .8
    tela("posicao"); r.foto("v06-posicao"); r.toca("arrow_back"); yield .6
    tela("cam"); r.toca("arrow_back"); yield .7
    tela("")
    # a Casa na central, com a pagina de um aparelho
    def faz(t):
        def vai(): c = socket.socket(socket.AF_UNIX); c.connect(os.environ["XDG_RUNTIME_DIR"] + "/caixinha2.sock"); c.sendall(("faz " + t).encode()); c.settimeout(5); c.recv(200)
        threading.Thread(target=vai, daemon=True).start()
    faz("central casa"); yield 1.8
    r.foto("v07-central"); faz("inicio"); yield 1
    faz("abrir casa"); yield 1.5
    # o motor cai com a Casa aberta: a lista fica, apagada, e nada finge responder
    open(M + "/morre", "w").close(); yield 2.5
    r.tem("perdeu contato"); r.tem("Sem contato com os aparelhos"); r.tem("Garagem"); r.foto("v08-caiu")
