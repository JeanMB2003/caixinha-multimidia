import QtQuick
import ".."
import "Tempo.js" as T
// alarme ou temporizador tocando: por cima de tudo, inclusive do descanso
Item { id: k; readonly property var t: tp.tocando; property var u: ({}); readonly property bool aberto: !!t.tipo; onTChanged: if (t.tipo) u = t
    visible: opacity > 0; opacity: aberto ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 220 } }
    Fundo { anchors.fill: parent } Rectangle { anchors.fill: parent; color: "#66000000" } MouseArea { anchors.fill: parent; onWheel: {} }
    Rectangle { width: 92; height: 92; radius: 46; color: raiz.realce; anchors.horizontalCenter: parent.horizontalCenter; y: 150; Icone { anchors.centerIn: parent; text: k.u.tipo === "tempo" ? "hourglass_bottom" : "alarm"; tam: 48; color: raiz.sobreRealce } SequentialAnimation on rotation { running: k.aberto; loops: Animation.Infinite; NumberAnimation { to: 12; duration: 90 } NumberAnimation { to: -12; duration: 180 } NumberAnimation { to: 0; duration: 90 } PauseAnimation { duration: 700 } } }
    Column { anchors.horizontalCenter: parent.horizontalCenter; y: 270; Txt { anchors.horizontalCenter: parent.horizontalCenter; text: k.u.hora || ""; tam: 180; font.weight: Font.ExtraLight } Txt { anchors.horizontalCenter: parent.horizontalCenter; text: k.u.nome || ""; tam: 32; font.weight: Font.DemiBold } Txt { anchors.horizontalCenter: parent.horizontalCenter; tam: 20; text: k.u.tipo === "tempo" ? T.dura(k.u.total || 0) + " acabaram" : raiz.dia } }
    component B: Rectangle { id: b; property string texto; property string icone; property bool forte; signal tocou(); x: 40; width: k.width - 80; radius: 34; color: forte ? raiz.realce : Qt.alpha(raiz.painel, .9); Row { anchors.centerIn: parent; spacing: 14; Icone { text: b.icone; tam: 32; color: b.forte ? raiz.sobreRealce : "white"; anchors.verticalCenter: parent.verticalCenter } Txt { text: b.texto; tam: 26; font.weight: Font.DemiBold; color: b.forte ? raiz.sobreRealce : "white" } } MouseArea { anchors.fill: parent; enabled: k.aberto; onClicked: b.tocou() } }
    B { y: k.height - 366; height: 124; forte: true; icone: k.u.tipo === "tempo" ? "add" : "snooze"; texto: k.u.tipo === "tempo" ? "Mais 1 min" : "Adiar 10 min"; onTocou: tp.adia(k.u.tipo === "tempo" ? 1 : 10) }
    B { y: k.height - 226; height: 106; icone: "alarm_off"; texto: "Parar"; onTocou: tp.para() } }
