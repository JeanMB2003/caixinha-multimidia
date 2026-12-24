"""O que cada tipo de aparelho faz: numero da Tuya -> controle da tela, e controle -> comando. So sai comando do que esta mapeado aqui."""
import re

USOS = ("luz", "tomada", "nao")


def apelidos(v):
    """Outros nomes para falar a mesma luz: ate 6, sem repetir. Aceita lista ou texto com virgulas."""
    r = []
    for x in v if isinstance(v, list) else str(v or "").replace(";", ",").split(","):
        x = " ".join(str(x).split())[:30]
        if x and x.lower() not in [y.lower() for y in r]:
            r.append(x)
    return r[:6]


def proprio(c):
    """O nome que a pessoa deu. "Tecla 1" e "Ligar" sao nomes de fabrica: numa outra tecla enganariam."""
    n = c.get("nome") or ""
    return "" if re.fullmatch(r"Ligar|Tecla \d+", n) else n


def _num(v, ini, fim):
    return max(0, min(100, round((v - ini) * 100 / (fim - ini)))) if isinstance(v, (int, float)) and not isinstance(v, bool) else 0


def _hsv(t):
    """Cor da lampada: matiz, saturacao e forca, quatro casas em hexadecimal cada."""
    try:
        return [int(t[i:i + 4], 16) for i in (0, 4, 8)] if isinstance(t, str) and len(t) == 12 else [0, 1000, 1000]
    except ValueError:
        return [0, 1000, 1000]


def lista(a, vals):
    t, tk = a["tipo"], a.get("teclas") or {}
    if t == "cam":      # as opcoes de camera vao a parte (camera.lista): nao sao luz nem tomada
        return []
    out = []

    def poe(dp, k, nome, v, **m):
        out.append({"dp": dp, "k": k, "nome": nome, "v": v, **m})
    if t in ("int", "tom"):
        n = [d for d in map(str, range(1, 9)) if isinstance(vals.get(d), bool)]
        for d in n:
            c = tk.get(d) or {}
            poe(d, "liga", proprio(c) or ("Tecla " + d if len(n) > 1 else "Ligar"), vals[d], tecla=True, uso=c.get("uso") or ("luz" if t == "int" else "tomada"), area=c.get("area") or "", num=c.get("num") or "", apelidos=c.get("apelidos") or [])
        if a.get("categoria") == "kg" and isinstance(vals.get("16"), bool):
            poe("16", "liga", "Luz de fundo das teclas", vals["16"])
        if t == "tom" and isinstance(vals.get("19"), int) and not isinstance(vals["19"], bool):
            poe("19", "le", "Consumo", f"{vals['19'] / 10:.0f} W")
    elif t == "lam":
        novo = "20" in vals
        for d, k, nome, faixa in (("20", "liga", "Ligar", 0), ("22", "brilho", "Brilho", (10, 1000)), ("23", "tom", "Tom, quente a frio", (0, 1000)), ("24", "cor", "Cor", 0)) if novo else \
                (("1", "liga", "Ligar", 0), ("2" if isinstance(vals.get("2"), int) else "3", "brilho", "Brilho", (25, 255))):
            if d in vals and (k != "liga" or isinstance(vals[d], bool)):
                v = vals[d] if k == "liga" else round(_hsv(vals[d])[0] / 3.6) if k == "cor" else _num(vals[d], *faixa)
                if k == "brilho" and novo and vals.get("21") == "colour" and "24" in vals:
                    v = _num(_hsv(vals["24"])[2], 10, 1000)
                c = tk.get(d) or {} if k == "liga" else {}
                poe(d, k, proprio(c) or nome, v, num=c.get("num") or "", tecla=k == "liga", uso="luz", area=c.get("area") or "", apelidos=c.get("apelidos") or [], ativo=k not in ("tom", "cor") or vals.get("21") == ("white" if k == "tom" else "colour"))
    elif t == "cor":
        if "1" in vals:
            poe("1", "cortina", "Mover", str(vals["1"]))
    else:
        for d in sorted(vals, key=lambda x: int(x) if x.isdigit() else 0):
            v, c = vals[d], tk.get(d) or {}
            u = c.get("uso") or "nao"
            if isinstance(v, bool):
                poe(d, "liga" if u != "nao" else "le", c.get("nome") or "Função " + d, v if u != "nao" else "ligado" if v else "desligado", tecla=True, uso=u, area=c.get("area") or "", num=c.get("num") or "" if u != "nao" else "", apelidos=c.get("apelidos") or [])
            else:
                poe(d, "le", "Função " + d, "texto" if isinstance(v, str) and len(v) > 12 else str(v))
    return out


def comando(a, vals, dp, v):
    """{numero: valor} para o aparelho, ou None se nao pode."""
    if a["tipo"] == "cam":
        import camera      # aqui dentro: camera tambem usa este arquivo
        return camera.comando(vals, dp, v)
    f = next((f for f in lista(a, vals) if f["dp"] == dp), None)
    if not f or f["k"] == "le":
        return None
    if f["k"] == "liga":
        return {dp: v} if isinstance(v, bool) else None
    if f["k"] == "cortina":
        if a.get("inverte"):
            v = {"open": "close", "close": "open"}.get(v, v)
        return {dp: v} if v in ("open", "stop", "close") else None
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 100:
        return None
    if f["k"] == "brilho":
        if dp != "22":
            return {"1": True, dp: round(25 + v * 2.3)}
        if vals.get("21") == "colour" and "24" in vals:
            h, s, _ = _hsv(vals["24"])
            return {"20": True, "24": f"{h:04x}{s:04x}{max(10, round(v * 10)):04x}"}
        return {"20": True, "22": max(10, round(v * 10))}
    if f["k"] == "tom":
        return {"20": True, "21": "white", dp: round(v * 10)}
    forca = _hsv(vals.get("24"))[2] if vals.get("21") == "colour" else vals.get("22")
    return {"20": True, "21": "colour", dp: f"{round(v * 3.6) % 360:04x}{1000:04x}{max(10, forca if isinstance(forca, int) else 1000):04x}"}
