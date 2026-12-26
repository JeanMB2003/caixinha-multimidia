import QtQuick
import ".."
import "../pecas"
import "../widgets" as W
// app Monitor: uso do servidor, a ultima hora, as placas e os conteineres. Em tela cheia e no flutuante da bandeja
Item { id: mo; property bool noFloat: false; readonly property bool solto: noFloat || height < 800; readonly property real mg: width < 560 ? 14 : 22; property string filtro: "ligados"
    // as pecas vem dos widgets: aqui vai o que elas esperam de um
    Item { id: w; readonly property color tx: "white"; readonly property color leve: Qt.rgba(1, 1, 1, .08); readonly property color ac: raiz.realce; readonly property color sobreAc: raiz.sobreRealce; readonly property real et: 1; readonly property bool vivo: mo.visible; readonly property bool amostra: false; readonly property string tipo: "monitor" }
    W.Le { de: "uso"; cada: 3000 } W.Le { de: "maquinas"; cada: 5000 }
    readonly property var us: wd.uso; readonly property var aneis: us.itens || []; readonly property var hist: us.hist || []
    readonly property var on: wd.maquinas.filter(m => m.on)
    readonly property var vistas: filtro === "todos" ? wd.maquinas : filtro === "ligados" ? on : wd.maquinas.filter(m => !m.on)
    Txt { visible: !mo.noFloat; x: mo.mg + 2; y: mo.solto ? 6 : 22; text: "Monitor"; tam: mo.solto ? 20 : 30; font.weight: Font.DemiBold }
    Txt { visible: !mo.solto && !!mo.us.ligado; anchors.right: parent.right; anchors.rightMargin: mo.mg + 2; y: 36; tam: 14; opacity: .75; text: "Ligado há " + mo.us.ligado }
    Txt { visible: !mo.aneis.length; anchors.centerIn: parent; width: parent.width - 60; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; opacity: .75; text: "Esperando o servidor…\nEle é configurado em Ajustes, Conexões." }
    Rola { visible: mo.aneis.length > 0; x: mo.mg; y: mo.noFloat ? 0 : mo.solto ? 44 : 84; width: mo.width - 2 * mo.mg; height: mo.height - y - (mo.solto ? 14 : 36)
        Rectangle { id: ca; width: parent.width; height: d + 76; radius: 22; color: Qt.rgba(1, 1, 1, .08); readonly property real d: Math.min(mo.solto ? 112 : 170, (width - 48) / Math.max(3, mo.aneis.length))
            Row { x: (ca.width - ca.d * mo.aneis.length - spacing * (mo.aneis.length - 1)) / 2; y: 14; spacing: Math.max(8, (ca.width - ca.d * mo.aneis.length) / (mo.aneis.length + 1))
                Repeater { model: mo.aneis.length; Item { id: an; required property int index; readonly property var q: mo.aneis[index] || ({ v: 0, cor: "white" }); width: ca.d; height: ca.d + 54
                    W.Anel { width: ca.d; height: ca.d; cor: an.q.cor; v: an.q.v; Behavior on v { NumberAnimation { duration: 500; easing.type: Easing.OutCubic } } }
                    Column { width: ca.d; y: (ca.d - height) / 2; Txt { width: parent.width; horizontalAlignment: Text.AlignHCenter; text: an.q.v + "%"; tam: ca.d * .21; font.weight: Font.Bold } Txt { width: parent.width; horizontalAlignment: Text.AlignHCenter; text: an.q.n || ""; tam: Math.max(13, ca.d * .12); opacity: .85 } }
                    Txt { y: ca.d + 8; x: -8; width: ca.d + 16; horizontalAlignment: Text.AlignHCenter; text: an.q.a || ""; tam: 13; font.weight: Font.DemiBold } Txt { y: ca.d + 27; x: -8; width: ca.d + 16; horizontalAlignment: Text.AlignHCenter; text: an.q.b || ""; tam: 12.5; opacity: .75 } } } } }
        Rectangle { visible: mo.hist.length > 2; width: parent.width; height: mo.solto ? 128 : 190; radius: 22; color: Qt.rgba(1, 1, 1, .08)
            Txt { x: 16; y: 11; text: "Última hora"; tam: 15; font.weight: Font.DemiBold }
            Row { anchors.right: parent.right; anchors.rightMargin: 16; y: 13; spacing: 14; Repeater { model: [["CPU", "#4FA3E8"], ["RAM", "#E8961E"]]; Row { required property var modelData; spacing: 6; Rectangle { width: 9; height: 9; radius: 5; color: modelData[1]; anchors.verticalCenter: parent.verticalCenter } Txt { text: modelData[0]; tam: 13; opacity: .85 } } } }
            Curva { x: 16; y: 42; width: parent.width - 32; height: parent.height - 56; pontos: mo.hist } }
        Rectangle { visible: (mo.us.partes || []).length > 0; width: parent.width; height: bs.height + 20; radius: 22; color: Qt.rgba(1, 1, 1, .08); W.Barras { id: bs; x: 16; y: 10; width: parent.width - 32; lh: 34; nome: 124; valor: 112; itens: mo.us.partes || [] } }
        Txt { x: 4; text: "Contêineres"; tam: 17; font.weight: Font.DemiBold }
        Fichas { opcoes: [["ligados", "Ligados " + mo.on.length], ["desligados", "Desligados " + (wd.maquinas.length - mo.on.length)], ["todos", "Todos"]]; valor: mo.filtro; onMudou: v => mo.filtro = v }
        Repeater { model: mo.vistas.length; W.MaqLinha { required property int index; m: mo.vistas[index] || ({ nome: "", selo: "", cpu: 0, v: 0, mem: "" }); width: parent ? parent.width : 0 } }
        Txt { visible: !mo.vistas.length; x: 4; opacity: .7; text: "Nenhum" } } }
