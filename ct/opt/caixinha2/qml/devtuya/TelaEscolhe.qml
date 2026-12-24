import QtQuick
import ".."
import "../pecas"
import "Tipos.js" as T
// substituir, passo 2: qual entra no lugar
Tela { id: t; titulo: "Qual entra no lugar?"; sub: "No lugar de: " + (dv.alvo.nome || ""); readonly property var peso: ({ modelo: 0, tipo: 1 })
    readonly property var servem: dv.achados.filter(x => !x.motivo).sort((x, y) => (peso[x.igual] === undefined ? 2 : peso[x.igual]) - (peso[y.igual] === undefined ? 2 : peso[y.igual])); readonly property var fora: dv.achados.filter(x => !!x.motivo)
    botao: servem.length ? "Continuar" : ""; vale: !!dv.novoAp; onConfirmou: dt.faz("escolhe", { novo: dv.novoAp })
    function unico() { if (!dv.novoAp && servem.length === 1) dv.novoAp = servem[0].ref }
    Component.onCompleted: { dv.novoAp = ""; unico() } onServemChanged: unico()
    Passos { feito: 2 }
    Recado { visible: !t.servem.length; icone: "search_off"; titulo: "Nenhum aparelho novo serve"; texto: "Confira no app da Tuya se ele já está pareado, ligado e no Wi-Fi da casa. Depois volte e peça outro QR." }
    Secao { visible: t.servem.length > 0; texto: "Servem" }
    Caixa { visible: t.servem.length > 0; Repeater { model: t.servem; Lin { id: l; required property var modelData; required property int index; risco: index > 0; icone: T.tipo(modelData.tipo)[1]; cor: T.tipo(modelData.tipo)[2]; nome: modelData.nome; sub: modelData.igual === "modelo" ? "Do mesmo modelo" : modelData.igual ? "Do mesmo tipo" : T.tipo(modelData.tipo)[0]; toca: true; onTocou: dv.novoAp = modelData.ref
        Marca { um: true; on: dv.novoAp === l.modelData.ref } } } }
    Secao { visible: t.fora.length > 0; texto: "Não servem" }
    Caixa { visible: t.fora.length > 0; Repeater { model: t.fora; Lin { required property var modelData; required property int index; risco: index > 0; opacity: .7; icone: T.tipo(modelData.tipo)[1]; nome: modelData.nome; sub: modelData.motivo } } } }
