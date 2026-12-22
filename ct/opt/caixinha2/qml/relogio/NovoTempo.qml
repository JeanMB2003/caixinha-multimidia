import QtQuick
import ".."
Column { id: e; spacing: 16
    Component.onCompleted: mm.valor = 10
    Row { anchors.horizontalCenter: parent.horizontalCenter; Roda { id: hh; total: 24; nome: "h" } Roda { id: mm; total: 60; nome: "min" } Roda { id: ss; total: 60; nome: "s" } }
    Campo { id: nm; width: parent.width; dica: "Para quê? (opcional)"; icone: "label" }
    Row { spacing: 10; BotaoTexto { width: (e.width - 10) / 2; height: 56; texto: "Cancelar"; onTocou: p.folha = "" } BotaoTexto { width: (e.width - 10) / 2; height: 56; texto: "Começar"; destaque: true; onTocou: { var s = hh.valor * 3600 + mm.valor * 60 + ss.valor; if (!s) return; tp.novoTempo(s, nm.texto); nm.larga(); p.folha = "" } } } }
