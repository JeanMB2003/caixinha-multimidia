"""
Saida do mouse do Lan Mouse com uma janela por cima.

O Lan Mouse percebe que o ponteiro vai voltar para o PC por uma faixa invisivel de 1 px na borda esquerda, na
camada OVERLAY. As janelas do app na mesma camada abrem por cima dela e o mouse ficava preso na telinha. Aqui elas
deixam de receber entrada nesse 1 px (o desenho nao muda): o ponteiro chega na faixa do Lan Mouse.
"""
import cairo
from gi.repository import GLib

FOLGA = 1  # px livres na borda esquerda (o lado do PC)


def regiao():
    return cairo.Region(cairo.RectangleInt(FOLGA, 0, 8000, 8000))


def libera(w):
    """Chamar uma vez por janela. Nao usar nas que cuidam da propria area de toque (ver PROPRIA)."""
    def aplica(*_):
        s = w.get_surface()
        if s is not None:
            s.set_input_region(regiao())
        return False
    w.connect("map", lambda *_: (aplica(), GLib.idle_add(aplica))[0])


# janelas que trocam a area de toque sozinhas (toques passam direto / so a pilula)
PROPRIA = ("arrasta-tela", "lixeira", "divisor", "cantos", "previa")
