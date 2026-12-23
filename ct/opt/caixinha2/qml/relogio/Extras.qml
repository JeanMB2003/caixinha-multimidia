import QtQuick
import ".."
import "../widgets" as W
import "../avisos"
import "Tempo.js" as T
// no descanso, embaixo da data: temporizador, alarme, avisos, e o aviso que acabou de chegar.
// Claro: mensagem mostra so o nome do app, 7 s. Escuro: mensagem so soma; pessoa na camera aparece fraquinha
Item { id: ex; property bool escuro; property color cor: "white"; property var a: null; property bool vista: false; property int vindos: 0
    readonly property var t: T.primeiro(tp.tempos)
    readonly property real alto: vista ? 54 + ct.height : 34      // quanto ocupa agora: o relogio abre espaco
    Connections { target: descansa; function onMudou() { if (!descansa.aberto) { ex.vista = false; ex.vindos = 0 } } }
    Connections { target: av; function onChega(id, renova) {
        if (!descansa.aberto) return
        var n = av.lista.find(y => y.id === id), q = aj.v.notif_descanso; if (!n) return
        if (!renova) ex.vindos++
        var cam = !!n.cam; if (q === "nada" || (q === "urgentes" && !cam) || (ex.escuro && !cam)) return
        ex.a = n; ex.vista = true; some.interval = cam ? aj.v.notif_segundos * 1000 : 7000; some.restart() } }
    Timer { id: some; onTriggered: ex.vista = false }
    component Ficha: Row { id: f; property string icone; property string texto; spacing: 6; visible: !!texto; Icone { text: f.icone; tam: 21; color: ex.cor; anchors.verticalCenter: parent.verticalCenter } Txt { text: f.texto; tam: 19; color: ex.cor } }
    Row { anchors.horizontalCenter: parent.horizontalCenter; spacing: 26; opacity: ex.escuro ? .8 : .95
        Ficha { icone: "hourglass_top"; texto: ex.t ? T.conta(T.resta(ex.t, raiz.agora)) : "" } Ficha { icone: "alarm"; texto: tp.proximo.hora ? (tp.proximo.dia === "hoje" ? "" : tp.proximo.dia + " ") + tp.proximo.hora : "" } Ficha { icone: "notifications"; texto: ex.vindos ? String(ex.vindos) : "" } }
    Item { y: 44; width: parent.width; height: ct.height; opacity: ex.vista ? (ex.escuro ? .4 : 1) : 0; visible: opacity > 0; Behavior on opacity { NumberAnimation { duration: 260 } }
        Rectangle { id: ct; anchors.horizontalCenter: parent.horizontalCenter; readonly property bool cam: !!ex.a && !!ex.a.cam; width: cam ? 400 : li.width + 40; height: cam ? 288 : 64; radius: cam ? 26 : 32; color: ex.escuro ? "#101010" : Qt.alpha(raiz.painel, .92); border.width: 1; border.color: Qt.rgba(1, 1, 1, .14)
            Loader { active: ct.cam && ex.vista && aj.v.notif_pip; x: 8; y: 8; width: 384; height: 216; sourceComponent: W.Recorte { raio: 20; Video { anchors.fill: parent; cam: ex.a.cam } } }
            Row { id: li; x: 20; y: ct.cam ? 234 : 10; spacing: 12; Bola { a: ex.a || ({}); tam: 44; visible: !!ex.a } Txt { anchors.verticalCenter: parent.verticalCenter; tam: 18; font.weight: Font.DemiBold; text: !ex.a ? "" : ct.cam ? ex.a.titulo : aj.v.notif_privado ? ex.a.gnome : ex.a.gnome + " · " + ex.a.titulo; width: Math.min(implicitWidth, 420) } } } } }
