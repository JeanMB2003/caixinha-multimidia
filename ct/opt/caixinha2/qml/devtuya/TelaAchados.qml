import QtQuick
import ".."
import "../pecas"
import "Tipos.js" as T
Tela { id: t; titulo: "Escolha os aparelhos"; sub: "Passo 3 de 4"; property var marcados: ({}); property bool mexeu: false
    readonly property var novos: dv.achados.filter(a => a.pode && !a.guardado); readonly property int velhos: dv.achados.filter(a => a.guardado).length; readonly property var nao: dv.achados.filter(a => !a.pode && !a.guardado); readonly property int n: novos.filter(a => marcados[a.ref]).length
    // os que estao na rede ja vem marcados. A tela pode abrir antes de a lista chegar
    function marca() { if (mexeu) return; const m = {}; novos.forEach(a => { if (a.rede) m[a.ref] = true }); marcados = m }
    Component.onCompleted: marca(); onNovosChanged: marca()
    botao: n ? "Adicionar " + n : novos.length ? "Marque um aparelho" : dv.dentro ? "Voltar para a Casa" : ""; vale: n > 0 || !novos.length; onConfirmou: { if (!n) { dv.conclui(); return } dv.esperaNovos(); dt.faz("guarda", { refs: novos.filter(a => marcados[a.ref]).map(a => a.ref) }) }
    Passos { feito: 3 }
    Recado { visible: !t.novos.length; icone: "search_off"; titulo: "Nenhum aparelho novo"; texto: t.velhos ? "Os que você tem na conta já estão na Casa. Se falta um, veja no app da Tuya se ele está pareado nesta conta." : "Confira no app da Tuya se eles já estão pareados nesta conta." }
    Secao { visible: t.novos.length > 0; texto: "Prontos para usar" }
    Caixa { visible: t.novos.length > 0; Repeater { model: t.novos; Lin { id: l; required property var modelData; required property int index; risco: index > 0; icone: T.tipo(modelData.tipo)[1]; cor: T.tipo(modelData.tipo)[2]; nome: modelData.nome; sub: T.tipo(modelData.tipo)[0] + (modelData.rede ? "" : " · desligado ou longe do Wi-Fi"); toca: true
        onTocou: { t.mexeu = true; const m = Object.assign({}, t.marcados); m[modelData.ref] = !m[modelData.ref]; t.marcados = m } Marca { on: !!t.marcados[l.modelData.ref] } } } }
    Secao { visible: t.velhos > 0; texto: "Já estão na Casa" }
    Caixa { visible: t.velhos > 0; Lin { icone: "check"; cor: "#2FA866"; nome: t.velhos + (t.velhos > 1 ? " aparelhos" : " aparelho"); sub: "Nada muda" } }
    Secao { visible: t.nao.length > 0; texto: "Não dá para usar" }
    Caixa { visible: t.nao.length > 0; Repeater { model: t.nao; Lin { required property var modelData; required property int index; risco: index > 0; opacity: .7; icone: T.tipo(modelData.tipo)[1]; nome: modelData.nome; sub: modelData.central ? "Fica atrás de uma central: ainda não dá" : "Não aceita falar direto com a caixinha" } } } }
