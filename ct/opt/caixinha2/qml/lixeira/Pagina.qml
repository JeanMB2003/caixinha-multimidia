import QtQuick
import "../arquivos" as Ar
// a Lixeira e um app so dela: ver, recuperar e esvaziar. Voltar sai para onde a pessoa estava, nunca para o Arquivos
Item { id: a; readonly property real mg: width < 560 ? 14 : 22; property bool noFloat: false
    Ar.Pasta { x: a.mg; y: a.noFloat ? 0 : 8; width: a.width - 2 * a.mg; height: a.height - y - (a.noFloat ? 8 : 32); soLixo: true; noFloat: a.noFloat; onSaiu: raiz.guarda("lixeira") } }
