import QtQuick
// troca de pagina ou de aba dentro de um app: a nova desliza um pouco do lado certo e aparece.
// ao: o que diz qual pagina esta a vista (numero: o lado sai dele). Sem "ao", quem usa chama vai(1) ou vai(-1).
// Logo que o app abre nao faz nada: a abertura dele ja e a animacao
Item { id: e; property Item alvo; property var ao; property var antes; property real dx: 0; property real anda: 34; property real t: 1; property double desde: 0
    readonly property bool vista: !!alvo && !!alvo.parent && alvo.parent.visible
    function vai(lado) { if (!vista || Date.now() - desde < 350) return; an.stop(); dx = lado * anda; t = 0; an.start() }
    onVistaChanged: { desde = Date.now(); if (!vista) { an.stop(); t = 1 } }
    onAoChanged: { var l = typeof ao === "number" && ao < antes ? -1 : 1; if (antes !== undefined) vai(l); antes = ao }
    Component.onCompleted: { antes = ao; desde = Date.now() }
    NumberAnimation { id: an; target: e; property: "t"; from: 0; to: 1; duration: 240; easing.type: Easing.OutCubic }
    Translate { id: tr; x: e.dx * (1 - e.t) }
    Binding { target: e.alvo; property: "opacity"; value: .3 + .7 * e.t; when: !!e.alvo && e.t < 1 }
    onAlvoChanged: if (alvo) alvo.transform = [tr]
}
