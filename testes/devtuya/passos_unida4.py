"""Os erros e o fim da lista, dentro da Casa: codigo recusado, a mao, trocar com teclas repetidas, aparelho parecido, e a Casa sem nenhum aparelho."""
import os
from passos_unida import MARCA, V, chama, comeco  # noqa: F401
APP = "casa"; M = os.environ["CXM"]


def passos(r):
    for n in ("novos", "escaneou"): open(f"{M}/{n}", "w").close()
    yield 6
    pn, dev, tela, deck = comeco(r)
    r.toca("Adicionar"); yield .8
    r.escreve(0, "errado1"); r.toca("Continuar"); yield 1.5
    r.tem("não aceitou esse código"); r.foto("x01-recusado"); r.toca("Adicionar à mão"); yield .7
    tela("mao"); r.escreve(0, "Luz de teste"); r.escreve(1, "curto"); r.escreve(2, "curta"); r.toca("Guardar"); yield 1
    r.tem("16 a 32"); r.foto("x02-mao"); r.toca("arrow_back"); yield .6
    tela("entra"); r.toca("arrow_back"); yield .7
    tela(""); r.ap("id-inter-tres1", "aparece"); chama(dev, "vai", "a1", "n2", "troca"); yield .8
    tela("troca"); r.escreve(0, "certo123"); r.toca("Mostrar o QR"); yield 4
    tela("escolhe"); r.toca("Interruptor novo"); yield .4
    r.toca("Continuar"); yield 2.5
    tela("confere"); r.tem("Qual tecla nova acende cada luz?"); r.toca("Tecla 1", 1); yield .5
    r.tem("Duas luzes na mesma tecla"); r.foto("x03-repete"); r.toca("Tecla 2", 1); yield .4
    r.toca("Trocar"); yield 1.6
    tela("trocado"); r.toca("Concluir"); yield .8
    tela(""); r.tem("Lavanderia"); r.ap("id-lampada-001", "some"); r.ap("id-lampada-002", "aparece", produto="keytg5kq8gvkv9dh"); yield 6
    chama(dev, "ir", "avisos"); yield .6
    r.tem("apareceu um parecido"); r.foto("x04-parecido"); r.toca("arrow_back"); yield .6
    for _ in range(16):      # tira todos
        m = V(dev.property("meus"))
        if not m: break
        chama(dev, "vai", m[0]["ref"], "", "ajustes"); yield .5
        t = next(t for t in r.textos() if t in ("Tirar da casa", "Tirar o aparelho inteiro da casa")); r.toca(t); yield .3
        r.toca("Toque de novo"); yield .6
    tela(""); r.tem("Nenhum aparelho ainda"); r.tem("Adicionar"); r.foto("x05-vazia")
