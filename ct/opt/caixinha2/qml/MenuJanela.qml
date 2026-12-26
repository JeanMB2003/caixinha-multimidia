import QtQuick
import "monitores/monitores.js" as Mon
// tocar na pilula da janela solta: o cartao nasce dela, recortado, com as letras ja cheias e do tamanho certo. No outro monitor ele aparece la
Item { id: m; property bool aberto: false; property int u: 0; property real px: 0; property Item chao: null; property Item dono: null; parent: chao || raiz; anchors.fill: parent; onChaoChanged: aberto = false; visible: k > 0; enabled: aberto
    property real k: aberto ? 1 : 0; Behavior on k { NumberAnimation { duration: m.aberto ? 260 : 150; easing.type: Easing.OutCubic } }
    property string ident: ""; property bool cheia: false; property real pe: 0; property rect g      // guardados ao abrir: fechando, o cartao nao muda por dentro
    // dono: a PilulaCheia.qml de quem esta em tela cheia. O cartao nasce no alto do monitor
    function abreCheia(p) { peloMouse = false; dono = p; u = p.u; chao = p.chao; meia = p.metade !== ""; ident = raiz.identDe(u); cheia = false; px = p.x + p.width / 2; g = Qt.rect(p.x, 0, p.width, m.height); pe = 0; aberto = true }
    function janela(enche) { var w = u; (chao || raiz).solta(w); var s = raiz.soltas[w]; if (enche && s && !s.max) raiz.aumenta(w) }
    function abre(uid, x, onde) { var s = raiz.soltas[uid]; if (!s) return; peloMouse = false; dono = null; meia = false; u = uid; chao = onde; ident = raiz.identDe(uid); cheia = !!s.max; var dx = onde ? onde.dx : 0, dy = onde ? onde.dy : 0
        px = x - dx; g = Qt.rect(s.x - dx, s.y - dy, s.w, s.h); pe = (onde ? onde.docaVista : raiz.docaVista) ? 84 : 0; aberto = true }
    // encaixou numa proporcao: o cartao recolhe para a pilula onde ela esta agora, e nao onde estava ao abrir
    // aberto so por o mouse parar na pilula: ao sair de cima dos dois, ele fecha. Clicou na pilula: fica
    property bool peloMouse: false; readonly property var rato: (chao || raiz).ponteiro
    Timer { interval: 350; running: m.aberto && m.peloMouse && !!m.rato && m.rato.visible && !(m.rato.x > c.x - 14 && m.rato.x < c.x + c.width + 14 && m.rato.y > c.y - 36 && m.rato.y < c.y + c.height + 36); onTriggered: m.aberto = false }
    property var segue: null; onAbertoChanged: if (aberto) { segue = null; var p = raiz.propDe(u); acesa = p && !dono ? p.nome : ""; cabem = Mon.PROPS.map(q => !!raiz.encaixeDe(u, q[1])) }
    property string acesa: ""; property var cabem: []
    readonly property real fx: segue ? segue.x + segue.width / 2 - (chao ? chao.dx : 0) : px; readonly property real fy: segue ? segue.y + 12 - (chao ? chao.dy : 0) : 0
    function encaixa(nome, cabe) { if (!cabe) return raiz.avisa(nome + " não cabe neste monitor"); var w = u; segue = raiz.janelasDe(ident).find(j => j.uid === w) || null; aberto = false; raiz.proporcao(w, nome) }
    property bool meia: false      // de uma metade: "Tela cheia" no lugar de "Em janela"
    function larga(t) { if (chao === t) { aberto = false; dono = null; chao = null } }      // o monitor dela saiu
    function faz(f) { aberto = false; f() }
    readonly property var viva: u ? raiz.soltas[u] : null; readonly property bool some: aberto && (dono ? dono.u !== u : !viva || !viva.on || !!viva.tela || raiz.foco !== u); onSomeChanged: if (some) aberto = false
    MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons; onPressed: e => { if (m.dono) { e.accepted = false; if (e.y >= 28 || e.x < m.g.x || e.x >= m.g.x + m.g.width) m.aberto = false; return }      // tela cheia: o toque fora fecha e ja vale no app. Na faixa ele segue aberto: quem decide e ela, e so arrastar fecha
            if (e.y >= m.g.y - 16 && e.y < m.g.y + 28 && e.x >= m.g.x && e.x < m.g.x + m.g.width) e.accepted = false; else m.aberto = false } onWheel: w => w.accepted = !m.dono }
    Rectangle { id: c; readonly property real h: 254; readonly property bool cima: m.g.y + 30 + h > m.height - m.pe - 8 && m.g.y - h - 8 >= 12
        readonly property real cx: Math.max(12, Math.min(m.width - 412, m.px - 200)); readonly property real cy: cima ? m.g.y - h - 8 : Math.max(12, Math.min(m.height - m.pe - 8 - h, m.g.y + 30))
        readonly property real ex: Math.max(0, Math.min(328, m.px - cx - 36)) * (1 - m.k)      // de onde ele abre: a pilula
        x: m.segue ? cx + (m.fx - 36 - cx) * (1 - m.k) : cx + ex; width: 72 + 328 * m.k; height: 4 + (h - 4) * m.k; y: m.segue ? cy + (m.fy - cy) * (1 - m.k) : cima ? cy + h - height : cy + (m.g.y + 12 - cy) * (1 - m.k); radius: Math.min(30, height / 2); color: Qt.rgba(raiz.painel.r, raiz.painel.g, raiz.painel.b, 1); border.width: 1; border.color: Qt.rgba(1, 1, 1, .22)
        MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons; onWheel: {} }
        component Bot: Item { id: b; property string icone; property string texto; signal tocou(); width: 88.5; height: 66
            Rectangle { anchors.fill: parent; radius: 22; color: Qt.rgba(1, 1, 1, mb.pressed ? .25 : mb.containsMouse ? .2 : .12); scale: mb.pressed ? .95 : 1; Behavior on color { ColorAnimation { duration: 140 } } Behavior on scale { NumberAnimation { duration: 110 } }
                Icone { y: 10; anchors.horizontalCenter: parent.horizontalCenter; text: b.icone; tam: 24 } Txt { y: 38; width: parent.width; horizontalAlignment: Text.AlignHCenter; text: b.texto; tam: 13; font.weight: Font.Medium } }
            MouseArea { id: mb; anchors.fill: parent; hoverEnabled: true; onClicked: b.tocou() } }
        Item { anchors.fill: parent; anchors.margins: 1; clip: true
            Item { x: c.cx - c.x - 1; y: c.cy - c.y - 1; width: 400; height: c.h
                Bolinha { x: 16; y: 16; ident: m.ident; tam: 46 }
                Txt { x: 74; y: 10; width: 310; height: 58; verticalAlignment: Text.AlignVCenter; text: raiz.nomeApp(m.ident) || m.ident; tam: 17; font.weight: Font.DemiBold }
                Row { x: 11; y: 77; spacing: 8
                    Bot { icone: m.cheia ? "filter_none" : "crop_square"; texto: m.cheia ? "Restaurar" : "Aumentar"; onTocou: m.faz(() => m.dono ? m.janela(true) : raiz.aumenta(m.u)) }
                    Bot { icone: "remove"; texto: "Minimizar"; onTocou: m.faz(() => raiz.minimiza(m.u)) }
                    Bot { icone: m.dono && !m.meia ? "fullscreen_exit" : "fullscreen"; texto: m.dono && !m.meia ? "Em janela" : "Tela cheia"; onTocou: m.faz(() => m.dono && !m.meia ? m.janela(false) : raiz.donoDe(m.u).poe(m.u, "cheia")) }
                    Bot { icone: "close"; texto: "Fechar"; onTocou: m.faz(() => raiz.fecha(m.u)) } }
                Txt { x: 14; y: 150; text: "Encaixar em"; tam: 13; opacity: .7 }
                Row { x: 11; y: 176; spacing: 8; Repeater { model: Mon.PROPS
                    Item { id: pr; required property int index; required property var modelData; readonly property bool on: m.acesa === modelData[0]; readonly property bool cabe: m.cabem[index] !== false; readonly property color tinta: on ? raiz.sobreRealce : "white"; width: 69.2; height: 66
                        readonly property real fw: Math.min(38, 24 * modelData[1])
                        Rectangle { anchors.fill: parent; radius: 22; color: pr.on ? raiz.realce : Qt.rgba(1, 1, 1, !pr.cabe ? .05 : mp.pressed ? .25 : mp.containsMouse ? .2 : .12); scale: mp.pressed ? .95 : 1; Behavior on color { ColorAnimation { duration: 140 } } Behavior on scale { NumberAnimation { duration: 110 } }
                            Rectangle { width: pr.fw; height: pr.fw / pr.modelData[1]; anchors.horizontalCenter: parent.horizontalCenter; y: 22 - height / 2; radius: 3; color: "transparent"; border.width: 2; border.color: pr.tinta; opacity: pr.cabe ? 1 : .35 }
                            Txt { y: 40; width: parent.width; horizontalAlignment: Text.AlignHCenter; text: pr.modelData[0]; tam: 13; font.weight: Font.Medium; color: pr.tinta; opacity: pr.cabe ? 1 : .45 } }
                        MouseArea { id: mp; anchors.fill: parent; hoverEnabled: true; onClicked: m.encaixa(pr.modelData[0], pr.cabe) } } } } } } }
}
