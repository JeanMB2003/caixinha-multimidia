import QtQuick
import ".."
import "Tijolos.js" as T
Item { id: t; property string tipo; property bool vivo: true; height: 86
    readonly property bool on: tipo === "dnd" ? aj.calado : tipo === "noite" ? !!cx.cores.noturno : tipo === "kronos" ? som.kronos : tipo === "teclado" ? raiz.teclado : false
    function faz() { switch (tipo) {
        case "dnd": acoes.faz("nao_perturbe"); break
        case "noite": acoes.faz("noturno"); break
        case "descanso": raiz.central = false; acoes.faz("descanso"); break
        case "kronos": som.poeKronos(!som.kronos); break
        case "papel": acoes.faz("ajustes", "papel"); break
        case "teclado": raiz.central = false; raiz.teclado = !raiz.teclado; break
        case "relogio": acoes.faz("abrir", "relogio"); break
        case "servidor": centralItem.vai("monitor"); break
        case "foto": raiz.central = false; fotoDepois.start(); break } }
    readonly property string pagina: ({ dnd: "dnd", noite: "noturno", descanso: "descanso", kronos: "voz", papel: "papel", teclado: "teclado" })[tipo] || ""
    Timer { id: fotoDepois; interval: 450; onTriggered: acoes.faz("foto_tela") }
    readonly property Item bolaLuz: bl
    Rectangle { id: bl; width: 56; height: 56; radius: 28; anchors.horizontalCenter: parent.horizontalCenter; color: t.on ? raiz.realce : Qt.rgba(1, 1, 1, m.pressed ? .24 : .10); scale: m.pressed ? .92 : 1; Behavior on scale { NumberAnimation { duration: 110 } }
        Icone { anchors.centerIn: parent; text: T.R[t.tipo][0]; tam: 25; color: t.on ? raiz.sobreRealce : "white" } }
    Txt { y: 62; width: parent.width; horizontalAlignment: Text.AlignHCenter; text: T.R[t.tipo][1]; tam: 13; font.weight: Font.DemiBold }
    signal segurou()
    MouseArea { id: m; anchors.fill: parent; enabled: t.vivo; pressAndHoldInterval: 450; onClicked: t.faz(); onPressAndHold: if (t.pagina) acoes.faz("ajustes", t.pagina) } }
