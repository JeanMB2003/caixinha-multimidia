import QtQuick
import "../vivo" as Vv
import ".."
import "../casa" as Ca
// a Casa solta por cima de qualquer app: abre no deck; a lista de fixados fica dentro, com voltar. Um tamanho so.
// Com o pino ela fica; sem ele, tocar fora fecha
Item { id: fj; anchors.fill: parent; property bool aberta: false; property bool bolha: false; property string quer
    readonly property int larg: 470; readonly property int alt: Math.min(680, raiz.pe - 24)
    readonly property bool fixo: aj.v.flut_fixo; readonly property var pn: ld.item
    property real px: raiz.width - larg - 14; property real py: 9999
    function abre(v) { if (v === "sair") { aberta = false; return } quer = v || "deck"; bolha = false; aberta = true; vai() }
    function vai() { if (!pn) return; pn.tela = quer === "lista" ? "lista" : "deck"; pn.fecha(); if (quer && quer !== "deck" && quer !== "lista") pn.abre(quer) }
    function prende() { px = Math.max(6, Math.min(raiz.width - (bolha ? 78 : larg + 6), px)); py = Math.max(8, Math.min(raiz.pe - (bolha ? 80 : alt + 8), py)) }
    visible: opacity > 0 && !descansa.aberto; opacity: aberta && !raiz.central ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 140 } }
    MouseArea { anchors.fill: parent; enabled: fj.aberta && !fj.fixo && !fj.bolha; onPressed: fj.aberta = false }
    Rectangle { visible: fj.bolha; x: Math.max(6, Math.min(raiz.width - 78, fj.px)); y: Math.max(40, Math.min(raiz.pe - 80, fj.py)); width: 72; height: 72; radius: 36; color: raiz.painel; border.width: 2; border.color: raiz.realce; Icone { anchors.centerIn: parent; text: "home"; tam: 38 }
        Rectangle { visible: !!fj.pn && fj.pn.acesas > 0; x: 48; y: -4; width: 26; height: 26; radius: 13; color: raiz.realce; Txt { anchors.centerIn: parent; text: fj.pn ? fj.pn.acesas : ""; tam: 14; color: raiz.sobreRealce; font.weight: Font.DemiBold } }
        Pega { anchors.fill: parent; onTocou: { fj.bolha = false; fj.prende() } } }
    Rectangle { id: q; visible: !fj.bolha; width: fj.larg; height: fj.alt; x: Math.max(6, Math.min(raiz.width - width - 6, fj.px)); y: Math.max(8, Math.min(raiz.pe - height - 8, fj.py)); radius: 28; color: Qt.alpha(raiz.painel, .98); border.width: 1; border.color: Qt.rgba(1, 1, 1, .18)
        Vv.Vidro { anchors.fill: parent; anchors.margins: 1; raio: 27; cheio: 0 }
        MouseArea { anchors.fill: parent; onWheel: {} }
        Item { x: 16; y: 12; width: parent.width - 32; height: 48; readonly property bool volta: !!fj.pn && fj.pn.temVolta; Pega { anchors.fill: parent }
            Rectangle { visible: !parent.volta; width: 42; height: 42; radius: 21; color: raiz.realce; anchors.verticalCenter: parent.verticalCenter; Icone { anchors.centerIn: parent; text: "home"; tam: 24; color: raiz.sobreRealce } } Redondo { visible: parent.volta; icone: "arrow_back"; tam: 42; anchors.verticalCenter: parent.verticalCenter; onTocou: fj.pn.volta() }
            Column { x: 54; width: rb.x - 62; anchors.verticalCenter: parent.verticalCenter; Txt { width: parent.width; text: fj.pn ? fj.pn.titulo : "Casa"; tam: 21; font.weight: Font.DemiBold } Txt { width: parent.width; tam: 13; opacity: .75; text: fj.pn ? fj.pn.sub : "" } }
            Row { id: rb; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; spacing: 7
                BotaoTexto { visible: !!fj.pn && fj.pn.editando; height: 40; icone: "check"; texto: "Pronto"; destaque: true; onTocou: fj.pn.edita() }
                Redondo { visible: !!fj.pn && !!fj.pn.topo; icone: visible ? fj.pn.topo : ""; tam: 40; onTocou: fj.pn.tocaTopo() }
                Redondo { visible: !!fj.pn && fj.pn.arruma && !fj.pn.editando; icone: "edit"; tam: 40; onTocou: fj.pn.edita() }
                Redondo { icone: "push_pin"; tam: 40; destaque: fj.fixo; onTocou: { aj.muda("flut_fixo", !fj.fixo); cx.aviso(fj.fixo ? "Fica na tela" : "Fecha ao tocar fora") } }
                Redondo { icone: "remove"; tam: 40; onTocou: { fj.bolha = true; fj.px = q.x + q.width - 78; fj.py = q.y } } Redondo { icone: "close"; tam: 40; onTocou: fj.aberta = false } } }
        Loader { id: ld; active: fj.aberta; x: 16; y: 72; width: parent.width - 32; height: parent.height - y - 14; source: "../casa/Painel.qml"; onLoaded: { item.saiu.connect(() => { if (!fj.fixo) fj.aberta = false }); fj.vai() } }
    }
}
