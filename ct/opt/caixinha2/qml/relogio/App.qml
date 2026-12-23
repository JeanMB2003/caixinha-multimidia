import QtQuick
import ".."
// app Relogio: alarme, relogio mundial, cronometro e temporizador
Item { id: p; property int aba: 1; property double agora: Date.now(); property string folha      // folha: alarme, tempo, cidades
    property var editando: null
    readonly property bool solto: height < 800      // no flutuante da central: o titulo fica na cabeca dele e tudo encolhe
    readonly property int mg: solto ? 10 : 24; readonly property int topo: solto ? (aba === 0 && tp.proximo.falta ? 28 : 0) : 96; readonly property int barra: solto ? 62 : 82; readonly property int chao: solto ? 14 : 36
    readonly property var nomes: ["Alarme", "Relógio", "Cronômetro", "Temporizador"]
    Timer { interval: p.aba === 2 && tp.cron.desde ? 33 : 250; repeat: true; running: p.visible; onTriggered: p.agora = Date.now() }
    Component.onCompleted: if (raiz.relogioAba >= 0) { aba = raiz.relogioAba; raiz.relogioAba = -1 }
    Connections { target: raiz; function onRelogioAbaChanged() { if (raiz.relogioAba >= 0) { p.aba = raiz.relogioAba; p.folha = ""; raiz.relogioAba = -1 } } }
    Txt { visible: !p.solto; x: 24; y: 24; text: p.nomes[p.aba]; tam: 30; font.weight: Font.DemiBold }
    Txt { x: p.mg + 1; y: p.solto ? 0 : 66; visible: p.aba === 0 && !!tp.proximo.falta; text: "Próximo em " + tp.proximo.falta; tam: 14; color: raiz.realce; font.weight: Font.DemiBold }
    Redondo { visible: !p.solto; icone: "bedtime"; tam: 50; anchors.right: parent.right; anchors.rightMargin: 24; y: 20; onTocou: descansa.abre() }
    Entra { alvo: pgs; ao: p.aba }
    Loader { id: pgs; x: p.mg; y: p.topo; width: p.width - 2 * p.mg; height: p.height - p.topo - p.barra - p.chao - 10; source: ["PgAlarme.qml", "PgMundo.qml", "PgCrono.qml", "PgTempo.qml"][p.aba] }
    Rectangle { visible: p.aba === 0 || p.aba === 3; width: p.solto ? 62 : 82; height: width; radius: p.solto ? 20 : 26; color: mais.pressed ? Qt.darker(raiz.realce, 1.15) : raiz.realce; anchors.right: parent.right; anchors.rightMargin: p.mg; y: p.height - p.barra - p.chao - height - (p.solto ? 12 : 26); Icone { anchors.centerIn: parent; text: "add"; tam: 34; color: raiz.sobreRealce }
        MouseArea { id: mais; anchors.fill: parent; onClicked: { p.editando = null; p.folha = p.aba ? "tempo" : "alarme" } } }
    Rectangle { x: p.mg; width: p.width - 2 * p.mg; height: p.barra; y: p.height - p.barra - p.chao; radius: p.solto ? 22 : 28; color: Qt.rgba(1, 1, 1, .08); border.width: 1; border.color: Qt.rgba(1, 1, 1, .12)
        Rectangle { x: (p.solto ? 5 : 9) + p.aba * width; y: p.solto ? 5 : 9; width: (p.width - 2 * p.mg - (p.solto ? 10 : 18)) / 4; height: p.barra - (p.solto ? 10 : 18); radius: p.solto ? 18 : 22; color: raiz.realce; Behavior on x { NumberAnimation { duration: 240; easing.type: Easing.OutCubic } } }
        Row { x: p.solto ? 5 : 9; y: x; Repeater { model: ["alarm", "schedule", "timer", "hourglass_top"]; Rectangle { id: q; required property int index; required property string modelData; readonly property bool on: p.aba === index; width: (p.width - 2 * p.mg - (p.solto ? 10 : 18)) / 4; height: p.barra - (p.solto ? 10 : 18); radius: p.solto ? 18 : 22; color: "transparent"
            Column { anchors.centerIn: parent; spacing: 2; Icone { anchors.horizontalCenter: parent.horizontalCenter; text: q.modelData; tam: 23; color: q.on ? raiz.sobreRealce : "white"; Behavior on color { ColorAnimation { duration: 160 } } } Txt { anchors.horizontalCenter: parent.horizontalCenter; text: p.nomes[q.index]; tam: p.solto ? 12 : 13; font.weight: Font.DemiBold; color: q.on ? raiz.sobreRealce : "white"; Behavior on color { ColorAnimation { duration: 160 } } } } MouseArea { anchors.fill: parent; onClicked: p.aba = q.index } } } } }
    // folha de baixo para criar ou editar
    property string folhaV; onFolhaChanged: if (folha) folhaV = folha      // a que esta a vista, tambem enquanto desce
    property real kf: folha ? 1 : 0; Behavior on kf { NumberAnimation { duration: 240; easing.type: Easing.OutCubic } }
    MouseArea { anchors.fill: parent; visible: p.kf > 0; opacity: p.kf; enabled: !!p.folha; onClicked: p.folha = ""; onWheel: {} Rectangle { anchors.fill: parent; color: "#90000000" } }
    Rectangle { visible: p.kf > 0; opacity: Math.min(1, p.kf * 2); enabled: !!p.folha; x: 12; width: p.width - 24; height: Math.min(fl.item ? fl.item.implicitHeight + 48 : 0, p.height - 60); y: p.height - p.kf * (height + (raiz.teclado ? Math.max(24, p.height - raiz.pe + 8) : 34)); radius: 30; color: raiz.painel; border.width: 1; border.color: Qt.rgba(1, 1, 1, .15); MouseArea { anchors.fill: parent }
        Loader { id: fl; x: 24; y: 24; width: parent.width - 48; active: p.kf > 0 || !!p.folha; source: ({ alarme: "EditaAlarme.qml", tempo: "NovoTempo.qml", cidades: "Cidades.qml" })[p.folhaV] || "" } } }
