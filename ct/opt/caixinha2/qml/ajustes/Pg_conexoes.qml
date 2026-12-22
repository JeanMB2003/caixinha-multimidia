import QtQuick
import ".."
import "../pecas"
import "../paginas"
import "../barras"
Column { id: p; spacing: 12; property string qual; Component.onCompleted: con.testa()
    Repeater { model: [[false, "Serviços da casa"], [true, "Servidor da IA local"]]
        Column { id: gr; required property var modelData; width: p.width; spacing: 8; Rotulo { text: gr.modelData[1]; BotaoTexto { visible: !gr.modelData[0]; height: 38; texto: "Testar"; onTocou: { con.testa(); cx.aviso("Testando…") } } }
            Caixa { Repeater { model: con.lista.length
                Column { id: q; required property int index; readonly property var c: con.lista[index]; visible: c.ia === gr.modelData[0]; width: parent.width
                    Lin { risco: q.y > 1; icone: q.c.icone; cor: q.c.cor; nome: q.c.nome; sub: q.c.texto || "Testando…"; toca: true; onTocou: p.qual = p.qual === q.c.id ? "" : q.c.id; Rectangle { width: 11; height: 11; radius: 6; color: q.c.ok ? "#4ADE80" : q.c.texto ? "#FF8A80" : Qt.rgba(1, 1, 1, .3) } Icone { text: p.qual === q.c.id ? "expand_less" : "expand_more"; tam: 24 } }
                    Column { id: ed; visible: p.qual === q.c.id; width: parent.width; spacing: 8; bottomPadding: 12; property var novos: ({})
                        Txt { visible: !!q.c.dica; width: parent.width; wrapMode: Text.Wrap; maximumLineCount: 6; text: q.c.dica; tam: 13; opacity: .75 }
                        Repeater { model: ed.visible ? q.c.campos.length : 0; Column { id: ca; required property int index; readonly property var f: q.c.campos[index]; width: ed.width; spacing: 4; Txt { text: ca.f.nome; tam: 13; opacity: .8 }
                            Campo { width: parent.width; eco: ca.f.segredo ? TextInput.Password : TextInput.Normal; dica: ca.f.segredo ? (ca.f.tem ? "Já tem um guardado · digite para trocar" : "Falta preencher") : ""; Component.onCompleted: texto = ca.f.v; onEscreveu: s => ed.novos[ca.f.k] = s } } }
                        BotaoTexto { texto: "Guardar"; destaque: true; onTocou: { con.grava(q.c.id, ed.novos); p.qual = ""; raiz.teclado = false } } } } } } } } }
