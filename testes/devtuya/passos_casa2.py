"""O app Casa, o resto: deck de fabrica, cartao do nome por cima de tudo, Casa solta em "Tudo", central e pagina do inicio."""
import os, socket, threading
APP = "casa"
MARCA = lambda x: x.property("solta") is True and x.property("mg") is not None
def faz(t):
    def vai(): s = socket.socket(socket.AF_UNIX); s.connect(os.environ["XDG_RUNTIME_DIR"] + "/caixinha2.sock"); s.sendall(("faz " + t).encode()); s.settimeout(5); s.recv(200)
    threading.Thread(target=vai, daemon=True).start()
def passos(r):
    yield 4
    r.toca("palette"); yield .8
    r.toca("Acender" if "Acender" in r.textos() else "Apagar"); yield 1; r.toca("arrow_back"); yield .7
    r.foto("d01-tudo"); r.toca("edit"); yield .5
    r.toca("Cafeteira"); yield .7
    r.foto("d02-ajustes"); r.toca("arrow_back"); yield .8
    for i in range(6): r.toca("push_pin", i); yield .2
    r.toca("check"); yield .3
    r.toca("Meu deck"); yield .8
    r.toca("edit"); yield .5
    while "Não encontrado" in r.textos():
        n = len([t for t in r.textos() if t == "Não encontrado"]); r.toca("close", 0); yield .3
        if len([t for t in r.textos() if t == "Não encontrado"]) >= n: r.v("tirar do deck", False); break
    r.toca("check"); yield .5
    r.foto("d03-deck"); r.toca("Tudo"); yield .5
    r.toca("picture_in_picture_alt"); yield 1.5
    r.foto("d04-solta"); faz("flutuante sair"); yield .5
    faz("central casa"); yield 1.5
    r.foto("d05-central"); faz("inicio"); yield .6
    faz("pagina casa"); yield 2
    r.foto("d06-pagina")
