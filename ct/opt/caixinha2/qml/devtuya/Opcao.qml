import QtQuick
import ".."
import "../pecas"
import "Tipos.js" as T
// uma opcao da camera, com o controle que ela pede (o motor diz qual em k). Aviso do motor: so liga no segundo toque
Item { id: o; property var q: ({}); property string aparelho; property bool ligado: false; property bool risco: true; property bool avisa: false; property bool so: false   // so: unica do painel, o titulo ja diz o nome
    readonly property bool grande: q.k === "escolhe" || q.k === "nivel"; readonly property string dica: avisa ? q.aviso + ". Toque de novo" : T.opSub(q)
    width: parent ? parent.width : 400; height: co.height + 8; onVisibleChanged: avisa = false
    function manda(v) { if (v === true && q.aviso && !avisa) { avisa = true; esquece.restart(); return false } avisa = false; dv.manda(aparelho, q.dp, v); return true }
    Timer { id: esquece; interval: 5000; onTriggered: o.avisa = false }
    Rectangle { visible: o.risco; width: parent.width; height: 1; color: Qt.rgba(1, 1, 1, .10) }
    Column { id: co; y: 4; width: parent.width; spacing: 6; bottomPadding: o.grande ? 10 : 0
        Item { visible: !(o.so && o.grande); width: parent.width; height: o.grande ? 36 : 54
            Column { width: parent.width - 70; anchors.verticalCenter: parent.verticalCenter
                Txt { width: parent.width; text: T.opNome(o.q); tam: 16; font.weight: Font.DemiBold }
                Txt { visible: !!text && !o.grande; width: parent.width; tam: 13; opacity: o.avisa ? 1 : .78; color: o.avisa ? "#FFC36B" : "white"; text: o.dica } }
            Txt { visible: !o.grande && o.q.k !== "liga"; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; tam: 14; opacity: .85; text: o.q.v === undefined ? "" : String(o.q.v) }
            Chave { visible: o.q.k === "liga"; enabled: o.ligado; anchors.right: parent.right; valor: o.q.v === true; onMudou: v => { if (!o.manda(v)) pediu = -1 } } }
        Fichas { visible: o.q.k === "escolhe"; enabled: o.ligado; opacity: enabled ? 1 : .5; opcoes: o.q.k === "escolhe" ? T.opValores(o.q) : []; valor: o.q.v; onMudou: v => o.manda(v) }
        Arrasta { visible: o.q.k === "nivel"; enabled: o.ligado; icone: "volume_up"; atual: o.q.k === "nivel" ? o.q.v / 100 : 0; onSoltou: x => o.manda(Math.round(x * 100)) } } }
