import QtQuick
import ".."
import "../pecas"
Column { id: p; spacing: 12
    property string pede      // rede que esta pedindo a senha
    // tocar na linha da rede em uso esconde ou mostra o grafico
    readonly property string icGraf: aj.v.rede_grafico !== false ? "expand_less" : "expand_more"
    function setaEm(q) { return taxa.e.uso === q }
    function grafico() { aj.muda("rede_grafico", aj.v.rede_grafico === false) }
    Puxa { cada: 1000; f: () => taxa.le() }
    Puxa { cada: 15000; f: () => { wd.le("wifi"); red.le() } }
    Caixa {
        Lin { icone: "lan"; cor: "#4A7383"; nome: "Cabo"; toca: taxa.e.uso === "cabo"; onTocou: p.grafico(); sub: red.cabo.texto || "Vendo…"; Icone { visible: !!red.cabo.on && !p.setaEm("cabo"); text: "check"; tam: 22; color: raiz.realce } Icone { visible: p.setaEm("cabo"); text: p.icGraf; tam: 26 } }
        TaxaRede { de: "cabo" }
        Lin { icone: "wifi"; cor: "#1F9D63"; nome: "Wi-Fi"; toca: taxa.e.uso === "wifi"; onTocou: p.grafico(); sub: wd.wifi.falta || wd.wifi.rede || (wd.wifi.ligado ? "Ligado" : "Desligado"); Icone { visible: p.setaEm("wifi"); text: p.icGraf; tam: 26; anchors.verticalCenter: parent.verticalCenter } Chave { visible: !!wd.wifi.tem; valor: !!wd.wifi.ligado; onMudou: v => wd.wifiFaz("ligar", { valor: v }) } }
        TaxaRede { de: "wifi" } }
    Rotulo { visible: !!wd.wifi.ligado; text: "Redes por perto"; BotaoTexto { height: 40; texto: "Procurar"; onTocou: { wd.wifiFaz("procurar", {}); cx.aviso("Procurando redes…") } } }
    Caixa { visible: !!wd.wifi.ligado && lr.count > 0
        Repeater { id: lr; readonly property var de: wd.wifi.ligado ? wd.wifi.itens : []; model: de.length
            Column { id: li; required property int index; readonly property var modelData: lr.de[index] || lr.de[lr.de.length - 1] || ({}); width: parent.width
                Lin { risco: li.y > 1; icone: li.modelData.senha ? "wifi_lock" : "wifi"; cor: li.modelData.em_uso ? "#B2387E" : "#5F5A60"; nome: li.modelData.nome; sub: (li.modelData.em_uso ? "Conectada" : li.modelData.salva ? "Salva" : li.modelData.senha ? "Com senha" : "Aberta") + " · sinal " + (li.modelData.sinal > 60 ? "bom" : li.modelData.sinal > 35 ? "médio" : "fraco")
                    BotaoTexto { visible: !!li.modelData.salva; height: 40; texto: "Esquecer"; onTocou: raiz.pergunta("Esquecer " + li.modelData.nome + "?", "Para usar de novo vai ser preciso digitar a senha.", "Esquecer", () => wd.wifiFaz("esquecer", { nome: li.modelData.nome })) }
                    BotaoTexto { height: 40; texto: li.modelData.em_uso ? "Sair" : "Conectar"; onTocou: { var r = li.modelData; if (r.em_uso) wd.wifiFaz("desconectar", {}); else if (r.senha && !r.salva) { p.pede = p.pede === r.nome ? "" : r.nome; if (p.pede) Qt.callLater(se.foca) } else { wd.wifiFaz("conectar", { nome: r.nome }); cx.aviso("Conectando…") } } } }
                Item { visible: p.pede === li.modelData.nome; width: parent.width; height: visible ? 60 : 0
                    Campo { id: se; width: parent.width - 120; dica: "Senha da rede"; eco: olho.v ? TextInput.Normal : TextInput.Password; onPronto: vai.tocou() }
                    Redondo { id: olho; property bool v: false; icone: v ? "visibility_off" : "visibility"; tam: 36; x: se.width - 42; y: 6; onTocou: v = !v }
                    BotaoTexto { id: vai; anchors.right: parent.right; width: 110; texto: "Entrar"; destaque: true; onTocou: { if (se.texto.length < 8) return cx.aviso("A senha tem pelo menos 8 letras"); wd.wifiFaz("conectar", { nome: li.modelData.nome, senha: se.texto }); se.texto = ""; se.larga(); p.pede = ""; cx.aviso("Conectando…") } } } } } } }
