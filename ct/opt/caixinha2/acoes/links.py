"""Links por fora: "link youtube"."""


def mapa(cx, wd, lk):
    def link(v):
        x = lk.acha(v)
        if not x:
            return "nao achei esse link"
        wd.abreLink(x["url"])
    return {"link": link}
