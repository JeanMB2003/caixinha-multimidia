import QtQuick
import "Tipos.js" as T
Folha { id: f; property var a: ({}); titulo: "O que é este aparelho?"
    Grid { id: g; width: parent.width; columns: 2; spacing: 10
        Repeater { model: Object.keys(T.TIPOS); Quadro { required property string modelData; width: (g.width - 10) / 2; icone: T.tipo(modelData)[1]; nome: T.tipo(modelData)[0]; sub: T.tipo(modelData)[3]; on: f.a.tipo === modelData; onTocou: { if (f.a.tipo !== modelData) dv.configura({ ref: f.a.ref, tipo: modelData }); f.aberta = false } } } } }
