import QtQuick
// barra de cima de um app solto: arrasta, e os botoes: tela cheia da caixinha, guardar, aumentar, fechar
Rectangle { id: t; property int uid; property string ident; readonly property var g: raiz.soltas[uid]; height: 46; topLeftRadius: 18; topRightRadius: 18; color: raiz.painel
    readonly property bool frente: raiz.foco === uid
    Bolinha { x: 10; ident: t.ident; tam: 28; anchors.verticalCenter: parent.verticalCenter }
    Txt { x: 48; width: t.width - 48 - 178; text: raiz.nomeDe(t.uid); tam: 15; font.weight: Font.DemiBold; opacity: t.frente ? 1 : .6; anchors.verticalCenter: parent.verticalCenter }
    MouseArea { anchors.fill: parent; preventStealing: true; property point a; property real gx; property real gy
        onPressed: e => { raiz.traz(t.uid); a = mapToItem(raiz, e.x, e.y); gx = t.g.x; gy = t.g.y }
        onPositionChanged: e => { if (raiz.flutU === t.uid) raiz.flutU = 0; var q = mapToItem(raiz, e.x, e.y); raiz.mexeSolta(t.uid, { x: Math.max(80 - t.g.w, Math.min(raiz.width - 80, gx + q.x - a.x)), y: Math.max(0, Math.min(raiz.height - 150, gy + q.y - a.y)), max: null }) }
        onDoubleClicked: raiz.aumenta(t.uid) }
    Row { anchors.right: parent.right; anchors.rightMargin: 8; anchors.verticalCenter: parent.verticalCenter; spacing: 6
        Redondo { icone: "fullscreen"; destaque: true; tam: 36; onTocou: raiz.poe(t.uid, "cheia") }
        Redondo { icone: "remove"; tam: 36; onTocou: raiz.minimiza(t.uid) }
        Redondo { icone: t.g && t.g.max ? "filter_none" : "crop_square"; tam: 36; onTocou: raiz.aumenta(t.uid) }
        Redondo { icone: "close"; tam: 36; onTocou: raiz.fecha(t.uid) } } }
