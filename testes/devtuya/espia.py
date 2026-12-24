import os, json
M = os.environ["CXM"]
def passos(r):
    for n in ("novos", "escaneou"): open(f"{M}/{n}", "w").close()
    for i in ("id-lampada-002", "id-lampada-bra", "id-inter-tres1"): r.ap(i, "aparece")
    def e(q):
        v = r.dv.property("v"); v = v.toVariant() if hasattr(v, "toVariant") else v
        r.v("%s fase=%s erro=%s novoAp=%s troca=%s" % (q, v.get("fase"), v.get("erro"), r.dv.property("novoAp"), json.dumps(v.get("troca"), ensure_ascii=False)[:300]), True)
    yield 1
    r.toca("Lâmpada do quarto"); yield .8
    r.toca("settings"); yield .6
    r.toca("Substituir por outro"); yield .7
    r.escreve(0, "certo123"); r.toca("Mostrar o QR"); yield 4
    e("aberto"); r.toca("Lâmpada branca"); yield .1
    e("tocou"); yield .5
    e("depois"); r.toca("Continuar")
    for i in range(8): yield .4; e("cont %d" % i)
