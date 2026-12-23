import QtQuick
import ".."
// a Casa em janela pequena, igual na central e solta na tela: "Meu deck" e "Tudo"; segurar numa luz abre a luz, com voltar.
// Quem hospeda desenha a cabeca com titulo, sub, temVolta, deck (mostra o lapis) e editando
Item { id: pn; property string tela: "deck"; property string luz; property bool largo: false      // pagina inteira: quadros maiores
    signal saiu()          // abriu outra coisa por cima: quem hospeda decide se fecha
    readonly property bool deck: tela === "deck" && !luz
    readonly property bool temVolta: !!luz
    readonly property bool editando: deck && !!ld.item && ld.item.editando
    readonly property int acesas: Object.values(raiz.aparelhos).filter(a => a.dom === "light" && a.on).length
    readonly property string titulo: luz ? (raiz.aparelhos[luz] || {}).nome || "" : "Casa"
    readonly property string sub: editando ? "Puxe o canto, arraste ou toque" : acesas ? acesas + (acesas === 1 ? " luz acesa" : " luzes acesas") : "Tudo apagado"
    function volta() { luz = "" }
    function edita() { if (ld.item) ld.item.editando = !ld.item.editando }
    // -- o que esta no deck
    readonly property var itens: aj.v.deck || padrao
    readonly property var padrao: [{ id: "player:", t: "player", w: 4, h: 1 }].concat(cx.cameras.slice(0, 1).map(c => ({ id: "cam:" + c.id, t: "cam", k: c.id, w: 4, h: 2 }))).concat((aj.v.casa_fixos || wd.casaFixos).filter(i => raiz.aparelhos[i]).slice(0, 8).map(i => ({ id: "ha:" + i, t: "ha", k: i, w: 1, h: 1 })))
    function guarda(l) { aj.muda("deck", l) }
    function pino(id) { var k = "ha:" + id; guarda(itens.some(i => i.id === k) ? itens.filter(i => i.id !== k) : itens.concat([{ id: k, t: "ha", k: id, w: 1, h: 1 }])) }
    Rectangle { id: ab; visible: !pn.luz; width: parent.width; height: 46; radius: 23; color: Qt.rgba(1, 1, 1, .08); Rectangle { x: pn.tela === "deck" ? 4 : 4 + width; y: 4; width: (ab.width - 8) / 2; height: 38; radius: 19; color: raiz.realce; Behavior on x { NumberAnimation { duration: 240; easing.type: Easing.OutCubic } } }
        Row { x: 4; y: 4; Repeater { model: [["deck", "Meu deck"], ["lista", "Tudo"]]; Rectangle { id: q; required property var modelData; readonly property bool on: pn.tela === modelData[0]; width: (ab.width - 8) / 2; height: 38; radius: 19; color: "transparent"
        Txt { anchors.centerIn: parent; text: q.modelData[1]; tam: 15; font.weight: Font.DemiBold; color: q.on ? raiz.sobreRealce : "white"; Behavior on color { ColorAnimation { duration: 160 } } } MouseArea { anchors.fill: parent; onClicked: pn.tela = q.modelData[0] } } } } }
    Entra { alvo: ld; ao: pn.luz ? 2 : pn.tela === "deck" ? 0 : 1 } Entra { alvo: lz; ao: pn.luz ? 1 : 0 }
    Loader { id: ld; y: 58; width: parent.width; height: parent.height - y; visible: !pn.luz; source: pn.tela === "deck" ? "Quadros.qml" : "Lista.qml"
        onLoaded: if (pn.tela !== "deck") { item.doDeck = true; item.cheia = true; item.noDeck = Qt.binding(() => pn.itens.filter(i => i.t === "ha").map(i => i.k)); item.pinou.connect(i => pn.pino(i)); item.ajusta.connect(i => pn.luz = i) } }
    Loader { id: lz; active: !!pn.luz; width: parent.width; source: "Luz.qml"; onLoaded: item.ident = Qt.binding(() => pn.luz) } }
