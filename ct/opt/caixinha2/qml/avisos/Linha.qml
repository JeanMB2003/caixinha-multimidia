import QtQuick
import ".."
// um aviso dentro da central. Arrastar de lado tira
Item { id: l; property var a; property bool grupo: true; height: Math.max(62, co.height + 16)
    function abre() { if (a.cam) { raiz.central = false; raiz.abreAviso(a) } else if (a.app) { raiz.central = false; if (a.abre) av.usa(a.id, "default"); raiz.mostra(a.app, "cheia") } }
    Item { id: dentro; width: parent.width; height: parent.height; opacity: 1 - Math.min(.8, Math.abs(x) / 300)
        MouseArea { anchors.fill: parent; drag.target: dentro; drag.axis: Drag.XAxis; drag.filterChildren: true; onClicked: l.abre(); onReleased: if (Math.abs(dentro.x) > 110) av.tira(l.a.id); else dentro.x = 0; onCanceled: dentro.x = 0 }
        Bola { id: bo; a: l.a; tam: 40; x: 2; anchors.verticalCenter: parent.verticalCenter }
        Column { id: co; x: 54; width: parent.width - 54 - (di.width ? di.width + 10 : 0); anchors.verticalCenter: parent.verticalCenter
            Txt { width: parent.width; text: l.a.titulo; tam: 15; font.weight: Font.DemiBold }
            Txt { width: parent.width; text: l.a.texto; tam: 13; opacity: .8; maximumLineCount: 2; wrapMode: Text.Wrap }
            Txt { width: parent.width; text: (l.grupo ? l.a.gnome + " · " : "") + l.a.quando; tam: 12; opacity: .6 } }
        Row { id: di; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; spacing: 6
            Capao { visible: !!l.a.cam; width: 92; height: 54; cantos: 12; url: l.a.cam ? l.a.img : ""; reserva: { var k = l.a.cam ? cx.cameras.find(x => x.id === l.a.cam) : null; return k && k.url ? k.url + "?h=180" : "" } }
            BotaoTexto { visible: !!l.a.resp; height: 40; texto: "Responder"; onTocou: { raiz.central = false; raiz.avisosItem.responde(l.a.id) } }
            Repeater { model: l.a.resp ? [] : (l.a.acoes || []).slice(0, 1); BotaoTexto { required property var modelData; height: 40; texto: modelData[1]; destaque: true; onTocou: av.usa(l.a.id, modelData[0]) } } } }
}
