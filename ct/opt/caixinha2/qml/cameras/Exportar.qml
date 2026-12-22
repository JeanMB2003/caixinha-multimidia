import QtQuick
import ".."
import "Tipos.js" as T
// guarda um pedaco: comeca em volta de onde a pessoa esta vendo
Flow { id: x; property var pag; property real de: 0; property real ate: 0; spacing: 10
    onPagChanged: if (pag) { var h = pag.horaVista; de = h ? h - 15 : T.agora() - 90; ate = h ? h + 45 : T.agora() - 30 }
    component Passo: Rectangle { id: s; property string nome; property real v; signal mexe(real d); width: Math.max(270, (x.width - 10) / 2 - 1); height: 56; radius: 18; color: Qt.rgba(1, 1, 1, .08)
        Redondo { icone: "remove"; tam: 42; x: 7; y: 7; onTocou: s.mexe(-10); onSegurou: s.mexe(-60) } Redondo { icone: "add"; tam: 42; anchors.right: parent.right; anchors.rightMargin: 7; y: 7; onTocou: s.mexe(10); onSegurou: s.mexe(60) }
        Column { anchors.centerIn: parent; Txt { text: s.nome; tam: 12; opacity: .75; anchors.horizontalCenter: parent.horizontalCenter } Txt { text: s.v ? T.hm(s.v, true) : ""; tam: 17; font.weight: Font.DemiBold; anchors.horizontalCenter: parent.horizontalCenter } } }
    Passo { nome: "Começo"; v: x.de; onMexe: d => x.de = Math.min(x.ate - 5, x.de + d) }
    Passo { nome: "Fim"; v: x.ate; onMexe: d => x.ate = Math.max(x.de + 5, Math.min(T.agora() - 10, x.ate + d)) }
    BotaoTexto { icone: "file_download"; texto: "Guardar em Vídeos"; destaque: true; onTocou: { gr.trecho(x.pag.cam, x.de, x.ate); x.pag.painel = "" } }
    Txt { height: 48; verticalAlignment: Text.AlignVCenter; tam: 13; opacity: .75; text: "Tocar muda 10 s, segurar muda 1 min" }
}
