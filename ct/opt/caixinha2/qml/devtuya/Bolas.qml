import QtQuick
import ".."
import "Tipos.js" as T
// Holofote, Sirene e Modo privado: botoes redondos, com nome e estado embaixo. Quem tem aviso do motor so liga no segundo toque. Na pagina da camera, dentro da Casa
Row { id: b; property var a: ({}); property var qs: []; property string pede; readonly property var pedida: qs.find(f => f.dp === pede) || ({}); readonly property string aviso: pede ? (pedida.aviso || "") + ". Toque de novo para ligar" : ""; signal manda(string dp, bool v)
    height: 128; onVisibleChanged: pede = ""
    Timer { id: esquece; interval: 5000; onTriggered: b.pede = "" }
    Repeater { model: b.qs.length
        Item { id: k; required property int index; readonly property var q: b.qs[index] || ({}); readonly property var t: T.CAM_QUADROS[q.dp] || ["tune", q.nome || "", "Ligado", "Desligado"]; readonly property bool on: !!b.a.ligado && q.v === true; readonly property bool espera: b.pede === q.dp
            width: b.width / b.qs.length; height: b.height; opacity: b.a.ligado ? 1 : .5
            Rectangle { anchors.centerIn: bo; width: 88; height: 88; radius: 44; color: Qt.alpha(raiz.realce, .26); visible: k.on }
            Rectangle { id: bo; x: (k.width - 76) / 2; y: 6; width: 76; height: 76; radius: 38; scale: m.pressed ? .94 : 1; Behavior on scale { NumberAnimation { duration: 100 } }
                color: k.on ? raiz.realce : Qt.rgba(1, 1, 1, m.pressed ? .2 : .1); Behavior on color { ColorAnimation { duration: 140 } } border.width: k.espera ? 3 : k.on ? 0 : 1; border.color: k.espera ? "#FFC36B" : Qt.rgba(1, 1, 1, .14)
                Icone { anchors.centerIn: parent; text: k.t[0]; tam: 32; color: k.on ? raiz.sobreRealce : "white" } }
            Column { y: 90; width: parent.width
                Txt { width: parent.width; horizontalAlignment: Text.AlignHCenter; text: k.t[1]; tam: 15; font.weight: Font.DemiBold }
                Txt { width: parent.width; horizontalAlignment: Text.AlignHCenter; tam: 13; opacity: k.espera ? 1 : .78; color: k.espera ? "#FFC36B" : "white"; text: k.espera ? "Toque de novo" : k.on ? k.t[2] : k.t[3] } }
            MouseArea { id: m; anchors.fill: parent; enabled: !!b.a.ligado; onClicked: { const v = k.q.v !== true; if (v && k.q.aviso && !k.espera) { b.pede = k.q.dp; esquece.restart(); return } b.pede = ""; b.manda(k.q.dp, v) } } } } }
