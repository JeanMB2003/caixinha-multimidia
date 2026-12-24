import QtQuick
import ".."
import "../pecas"
// um texto de "Quem é", numa folha. Enter pula linha; so vale ao tocar em Salvar
Folha { id: e; property string campo; property string dica; property string explica; property int maximo: 300; property bool curto: false; property bool esperando: false
    signal salvou(string campo, string texto)
    function abre(c, titulo_, dica_, explica_, max_, texto_) { campo = c; titulo = titulo_; dica = dica_; explica = explica_; maximo = max_; curto = c === "nome"; esperando = false; t.text = texto_; aberta = true; foca(); t.cursorPosition = t.length }
    function foca() { t.forceActiveFocus(); if (aj.v.teclado_virtual) raiz.teclado = true }
    function larga() { if (t.activeFocus) { t.focus = false; raiz.teclado = false; raiz.devolveFoco() } }
    onAbertaChanged: if (!aberta) larga()
    Rectangle { width: parent.width; height: e.curto ? 48 : pq.limite < 420 ? 96 : 170; radius: 18; color: Qt.rgba(1, 1, 1, .12); border.width: t.activeFocus ? 2 : 0; border.color: raiz.realce
        Txt { visible: !t.text; x: 16; y: 12; width: parent.width - 32; wrapMode: Text.Wrap; maximumLineCount: 6; tam: 16; opacity: .6; text: e.dica }
        Flickable { id: fl; x: 16; y: 12; width: parent.width - 32; height: parent.height - 24; clip: true; contentHeight: t.height; boundsBehavior: Flickable.StopAtBounds; interactive: contentHeight > height
            TextEdit { id: t; width: fl.width; height: Math.max(implicitHeight, fl.height); wrapMode: TextEdit.Wrap; textFormat: TextEdit.PlainText; color: "white"; font.family: "Noto Sans"; font.pixelSize: 16; selectionColor: raiz.realce; selectedTextColor: raiz.sobreRealce
                onTextChanged: if (length > e.maximo) { var p = cursorPosition; remove(e.maximo, length); cursorPosition = Math.min(p, length) }
                Keys.onPressed: k => { if (e.curto && (k.key === Qt.Key_Return || k.key === Qt.Key_Enter)) { k.accepted = true; e.salva() } }
                onCursorRectangleChanged: { var c = cursorRectangle; if (c.y < fl.contentY) fl.contentY = c.y; else if (c.y + c.height > fl.contentY + fl.height) fl.contentY = c.y + c.height - fl.height } } }
        MouseArea { anchors.fill: parent; enabled: !t.activeFocus || aj.v.teclado_virtual && !raiz.teclado; onClicked: m => { e.foca(); t.cursorPosition = t.positionAt(m.x - 16, m.y - 12 + fl.contentY) } } }
    Item { width: parent.width; height: ex.height
        Txt { id: ex; width: parent.width - 80; wrapMode: Text.Wrap; maximumLineCount: 5; tam: 13; opacity: .75; text: e.explica }
        Txt { anchors.right: parent.right; tam: 13; opacity: .75; text: t.length + " de " + e.maximo } }
    function salva() { if (esperando) return; esperando = true; salvou(campo, t.text) }
    pe: [BotaoTexto { width: (parent.width - 10) / 2; texto: "Cancelar"; onTocou: e.aberta = false }, BotaoTexto { width: (parent.width - 10) / 2; texto: e.esperando ? "Salvando…" : "Salvar"; destaque: true; onTocou: e.salva() }] }
