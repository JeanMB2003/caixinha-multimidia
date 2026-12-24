"""Adicionar pela conta, a mao, substituir, erros, tirar ate ficar vazio."""
import os
M = os.environ["CXM"]
def marca(n, liga=True):
    f = f"{M}/{n}"
    if liga: open(f, "w").close()
    elif os.path.exists(f): os.remove(f)
def passos(r):
    marca("novos"); marca("escaneou", False); yield 1
    for i in ("id-lampada-002", "id-lampada-bra", "id-inter-tres1"): r.ap(i, "aparece")
    r.tela("lista"); r.toca("Adicionar"); yield .7
    r.tela("entra"); r.foto("20-codigo"); r.escreve(0, "errado1"); r.toca("Continuar"); yield 1.5
    r.tem("não aceitou esse código"); r.foto("21-codigo-errado")
    r.escreve(0, "certo123"); r.toca("Continuar"); yield 1.5
    r.tela("qr"); r.foto("22-qr"); marca("escaneou"); yield 4
    r.tela("achados"); r.foto("23-achados"); r.tem("Já estão aqui"); r.tem("Não dá para usar"); a = [x for x in r.textos() if x.startswith("Adicionar ")]; r.v("os da rede ja vem marcados", a == ["Adicionar 3"], a); r.toca("Lâmpada nova"); yield .5
    n = next((x for x in r.textos() if x.startswith("Adicionar ")), ""); r.v("conta os marcados", n[-1:].isdigit(), n); r.toca(n); yield 2.5
    r.tela("tipo"); r.tem("Passo 4 de 4"); r.foto("24-tipo-novo")
    ped = r.escuta(); r.toca("Guardar e ir ao próximo"); yield 1
    r.tela("tipo"); r.tem("aparelho 2 de"); r.v("olha o proximo na hora", any('"olha"' in x for x in ped), ped); r.escreve(0, "Varanda"); yield .3
    r.foto("25-tipo-novo-2"); r.toca("Guardar"); yield .8
    r.tela("lista"); r.tem("Varanda"); r.v("tecla sem nome cabe", "Tecla 1" in r.textos(), r.textos()); r.foto("26-lista-novos")
    r.toca("Adicionar"); yield .6
    r.toca("Adicionar à mão"); yield .6
    r.tela("mao"); r.escreve(0, "Luz de teste"); r.escreve(1, "curto"); r.escreve(2, "curta"); r.toca("Guardar"); yield 1
    r.tem("16 a 32"); r.foto("27-mao-erro"); r.toca("arrow_back"); yield .5
    r.tela("entra"); r.toca("arrow_back"); yield .6
    r.tela("lista"); r.toca("Lâmpada do quarto"); yield 1
    r.toca("settings"); yield .6
    r.toca("Substituir por outro"); yield .7
    r.tela("troca"); r.foto("28-troca"); r.escreve(0, "certo123"); r.toca("Mostrar o QR"); yield 4
    r.tela("escolhe"); r.foto("29-escolhe")
    ok = [x for x in ("Lâmpada nova", "Interruptor novo") if x in r.textos()]; r.v("ha quem sirva", bool(ok), r.textos())
    if ok:
        r.toca(ok[0]); yield .5
        r.toca("Continuar"); yield 3
        r.tela("confere"); r.foto("30-confere"); r.toca("Trocar"); yield 1.5
        r.tela("trocado"); r.foto("31-trocado"); r.toca("Desfazer"); yield 1.5
        r.tela("ap"); r.foto("32-desfeito"); r.toca("arrow_back"); yield .5
    r.tela("lista")
    for _ in range(12):      # tira todos: a lista vazia
        m = r.dv.property("meus"); m = m.toVariant() if hasattr(m, "toVariant") else m
        if not m: break
        r.dv.setProperty("qual", m[0]["ref"]); r.dv.setProperty("pagina", "ajustes"); yield .4
        r.toca("Tirar da caixinha"); yield .3
        r.toca("Toque de novo") if "Toque de novo" in r.textos() else r.toca("Tirar da caixinha"); yield .5
    r.tela("vazio"); r.foto("33-vazio")
