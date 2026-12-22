import QtQuick
import ".."
// pasta de apps na tela inicial: ate 4 icones dentro da bolinha
SoltoBase { id: s; nome: w.cfg.nome || "Pasta"
    Rectangle { anchors.fill: parent; radius: width / 2; color: Qt.alpha(raiz.painel, .72); border.width: 1; border.color: Qt.rgba(1, 1, 1, .16)
        Grid { anchors.centerIn: parent; columns: 2; spacing: 4; Repeater { model: (w.cfg.apps || []).slice(0, 4); Bolinha { required property string modelData; ident: modelData; tam: s.bola * .39 } } } }
    onTocou: inicioItem.abrePasta(w.chave) }
