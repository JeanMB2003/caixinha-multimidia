import QtQuick
import ".."
import "../relogio"
import "Tipos.js" as T
Item { id: i; property var pag; height: 170
    onPagChanged: if (pag) { var d = new Date(1000 * (pag.horaVista || T.agora() - 600)); hh.valor = d.getHours(); mm.valor = d.getMinutes() }
    Row { x: (i.width - width - 150) / 2; Item { width: 110; height: 170; clip: true; Roda { id: hh; total: 24; y: -30; width: 110 } } Txt { text: ":"; tam: 50; font.weight: Font.Light; anchors.verticalCenter: parent.verticalCenter } Item { width: 110; height: 170; clip: true; Roda { id: mm; total: 60; y: -30; width: 110 } } }
    BotaoTexto { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; width: 130; texto: "Ir"; destaque: true; onTocou: { var p = i.pag; p.vai(p.d0 + hh.valor * 3600 + mm.valor * 60) } }
}
