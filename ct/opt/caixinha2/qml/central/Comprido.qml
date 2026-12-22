import QtQuick
import ".."
import "Tijolos.js" as T
Rectangle { id: t; property string tipo; property bool vivo: true
    readonly property int acesas: { var n = 0; for (var k in raiz.aparelhos) { var a = raiz.aparelhos[k]; if (a.dom === "light" && a.on) n++ } return n }
    readonly property bool on: tipo === "wifi" ? !!(red.cabo.on || wd.wifi.rede) : tipo === "bt" ? !!wd.bt.ligado : tipo === "som" ? !!som.atual && som.mic >= 0 : false       // som: tem por onde sair e por onde entrar
    readonly property string sub: tipo === "wifi" ? wd.wifi.rede || (red.cabo.on ? "Cabo" : "Sem rede") : tipo === "bt" ? ((wd.bt.itens || []).find(x => x.on) || {}).nome || (wd.bt.ligado ? "Ligado" : "Desligado") : tipo === "som" ? som.atual || "Saída"
        : tipo === "casa" ? (acesas ? acesas + (acesas > 1 ? " luzes acesas" : " luz acesa") : "Tudo apagado") : tipo === "cams" ? (cx.cameras.length === 1 ? cx.cameras[0].nome : cx.cameras.length + " câmeras") : "Seus favoritos"
    height: 62; radius: 20; color: on ? raiz.realce : Qt.rgba(1, 1, 1, m.pressed ? .2 : .10); readonly property color tinta: on ? raiz.sobreRealce : "white"
    Rectangle { x: 12; width: 38; height: 38; radius: 19; anchors.verticalCenter: parent.verticalCenter; color: Qt.alpha(t.on ? raiz.sobreRealce : "#ffffff", .14); Icone { anchors.centerIn: parent; text: T.L[t.tipo][0]; tam: 21; color: t.tinta } }
    Column { x: 60; width: t.width - 60 - 30; anchors.verticalCenter: parent.verticalCenter; Txt { width: parent.width; text: T.L[t.tipo][1]; tam: 15; font.weight: Font.DemiBold; color: t.tinta } Txt { width: parent.width; text: t.sub; tam: 13; opacity: .8; color: t.tinta } }
    Icone { text: "chevron_right"; tam: 22; color: t.tinta; anchors.right: parent.right; anchors.rightMargin: 8; anchors.verticalCenter: parent.verticalCenter }
    signal tocou(); signal segurou()
    MouseArea { id: m; anchors.fill: parent; enabled: t.vivo; pressAndHoldInterval: 450; onClicked: t.tocou(); onPressAndHold: t.segurou() } }
