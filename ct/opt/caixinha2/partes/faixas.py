"""Mede o formato do video que esta na tela, pelas faixas pretas em volta dele. Vale para qualquer app: ninguem precisa contar."""
from PySide6.QtCore import QObject, Slot
from PySide6.QtGui import QImage

PRETO = 10      # ate aqui e preto (de 0 a 255)
FORMATOS = (9 / 16, 1, 4 / 3, 3 / 2, 16 / 10, 16 / 9, 1.85, 2, 2.2, 21 / 9, 2.35, 2.4, 2.76)


def exato(f):
    """O formato conhecido mais perto, se estiver a menos de 2,5%."""
    p = min(FORMATOS, key=lambda x: abs(x / f - 1))
    return p if abs(p / f - 1) < .025 else f


def mede(img):
    """-> (parte da largura, parte da altura) ocupadas pelo video; (0, 0) = tudo escuro, nao da para saber.
    As faixas sao sempre iguais dos dois lados; legenda dentro da faixa conta como video."""
    g = img.convertToFormat(QImage.Format.Format_Grayscale8)
    w, h, passo = g.width(), g.height(), g.bytesPerLine()
    if w < 16 or h < 16:
        return 0, 0
    b = bytes(g.constBits())
    cheia = [max(b[y * passo:y * passo + w]) > PRETO for y in range(h)]
    if sum(cheia) < h * .15:
        return 0, 0
    y0, y1 = cheia.index(True), h - 1 - cheia[::-1].index(True)
    tem = [max(b[y0 * passo + x:y1 * passo + x + 1:passo]) > PRETO for x in range(w)]
    x0, x1 = tem.index(True), w - 1 - tem[::-1].index(True)
    return (w - 2 * min(x0, w - 1 - x1)) / w, (h - 2 * min(y0, h - 1 - y1)) / h


class Faixas(QObject):
    @Slot(QImage, float, float, result="QVariantMap")
    def mede(self, img, larg, alt):
        """-> altura que o espaco devia ter para o video encostar nas quatro bordas; 0 = ainda nao sei.
        lados: sobra dos lados (precisa crescer); certo: e um formato de video conhecido.
        dupla: a faixa preta esta gravada dentro do proprio video, entao encolher so o deixaria menor."""
        pw, ph = mede(img)
        if not pw:
            return {"alt": 0, "dupla": False}
        folga_w, folga_h = pw < .975, ph < .975
        if folga_w and folga_h and min(pw, ph) < .5:      # aviso ou rodinha de carregar no meio do preto
            return {"alt": 0, "dupla": False}
        if folga_w:                        # sobra dos lados: precisa crescer
            f = exato(pw * larg / alt)
        elif folga_h:                      # sobra em cima e embaixo: da para encolher
            f = exato(larg / (ph * alt))
        else:
            return {"alt": alt, "dupla": False, "justo": True}
        return {"alt": larg / f, "dupla": folga_w and folga_h, "lados": folga_w, "certo": f in FORMATOS}
