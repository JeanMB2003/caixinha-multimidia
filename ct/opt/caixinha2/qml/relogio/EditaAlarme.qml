import QtQuick
import ".."
import "../pecas"
Column { id: e; spacing: 16; property var dias: p.editando ? p.editando.dias : []; property string luz: p.editando ? p.editando.luz : ""; property bool escolheLuz: false
    Component.onCompleted: { var a = p.editando, d = new Date(); hh.valor = a ? a.h : d.getHours(); mm.valor = a ? a.m : 0; nm.texto = a ? a.nome : "" }
    Row { anchors.horizontalCenter: parent.horizontalCenter; Roda { id: hh; total: 24 } Txt { text: ":"; tam: 60; font.weight: Font.Light; anchors.verticalCenter: parent.verticalCenter } Roda { id: mm; total: 60 } }
    Row { anchors.horizontalCenter: parent.horizontalCenter; spacing: 12; Repeater { model: ["S", "T", "Q", "Q", "S", "S", "D"]; Rectangle { id: q; required property int index; required property string modelData; readonly property bool on: e.dias.indexOf(index) >= 0; width: 50; height: 50; radius: 25; color: on ? raiz.realce : Qt.rgba(1, 1, 1, .12); Txt { anchors.centerIn: parent; text: q.modelData; font.weight: Font.DemiBold; color: q.on ? raiz.sobreRealce : "white" } MouseArea { anchors.fill: parent; onClicked: e.dias = q.on ? e.dias.filter(x => x !== q.index) : e.dias.concat([q.index]).sort() } } } }
    Campo { id: nm; width: parent.width; dica: "Nome (opcional)"; icone: "label" }
    Caixa { Lin { icone: "lightbulb"; cor: "#C27A10"; nome: "Acender uma luz junto"; sub: e.luz && raiz.aparelhos[e.luz] ? raiz.aparelhos[e.luz].nome : "Nenhuma"; seta: true; onTocou: e.escolheLuz = !e.escolheLuz } }
    Flow { visible: e.escolheLuz; width: parent.width; spacing: 8; Repeater { model: e.escolheLuz ? [{ id: "", nome: "Nenhuma" }].concat(Object.values(raiz.aparelhos).filter(x => x.dom === "light").slice(0, 12)) : []; BotaoTexto { required property var modelData; height: 42; texto: modelData.nome; destaque: e.luz === modelData.id; onTocou: { e.luz = modelData.id; e.escolheLuz = false } } } }
    Row { spacing: 10; width: parent.width; readonly property int n: p.editando ? 3 : 2
        BotaoTexto { visible: !!p.editando; width: (e.width - 20) / 3; height: 56; icone: "delete"; texto: "Apagar"; onTocou: { tp.tiraAlarme(p.editando.id); p.folha = "" } }
        BotaoTexto { width: (e.width - 10 * (parent.n - 1)) / parent.n; height: 56; texto: "Cancelar"; onTocou: p.folha = "" }
        BotaoTexto { width: (e.width - 10 * (parent.n - 1)) / parent.n; height: 56; texto: "Guardar"; destaque: true; onTocou: { tp.poeAlarme({ id: p.editando ? p.editando.id : "", h: hh.valor, m: mm.valor, nome: nm.texto, dias: e.dias, luz: e.luz, on: true }); nm.larga(); p.folha = "" } } } }
