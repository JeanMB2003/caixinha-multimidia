import QtQuick
import ".."
Ajustes { id: ch; ja: ajustesSolto.passa && ajustesSolto.subindo; Component.onCompleted: { vai(raiz.ajustesPag || raiz.levado); raiz.ajustesPag = ""; raiz.levado = ""; ajustesSolto.cheio = ch } Component.onDestruction: if (ajustesSolto.cheio === ch) ajustesSolto.cheio = null
    onFechou: { limpaBusca(); raiz.guarda("ajustes") } onMuda: { var p = pag, q = ch.mapToItem(raiz, 0, 0); ajustesSolto.encolhe(p, { x: q.x, y: q.y, w: ch.width, h: ch.height }) }
    Connections { target: raiz; function onAjustesPagChanged() { if (raiz.ajustesPag) { vai(raiz.ajustesPag); raiz.ajustesPag = "" } } } }
