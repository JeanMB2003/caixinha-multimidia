"""Onde o papel de parede e claro e onde e escuro: uma grade pequena de luz (0 preto, 1 branco), para as letras soltas trocarem de cor."""
COLS, LINS = 18, 32


def grade(arq):
    """Lista de LINS linhas com COLS numeros; vazia quando nao ha papel (fundo de sempre, escuro)."""
    if not arq:
        return []
    try:
        from PIL import Image
        im = Image.open(arq)
        im.draft("L", (COLS * 12, LINS * 12))
        v = im.convert("L").resize((COLS, LINS), Image.BOX).tobytes()
    except Exception as e:
        import sys
        print("luz:", type(e).__name__, e, file=sys.stderr)
        return []
    return [[round(x / 255, 2) for x in v[i * COLS:(i + 1) * COLS]] for i in range(LINS)]
