import QtQuick
Item { id: p; Cartaz {}
    Le { de: "wifi"; cada: 15000 }
    WItem { x: 16; y: 10; width: p.width - 32; icone: "wifi"; cor: "#1F9D63"; nome: "Wi-Fi"; ligado: !!wd.wifi.ligado; sub: wd.wifi.falta || wd.wifi.rede || (wd.wifi.ligado ? "Ligado" : "Desligado"); WChave { visible: !!wd.wifi.tem; valor: !!wd.wifi.ligado; onMudou: v => wd.wifiFaz("ligar", { valor: v }) } }
    ListView { x: 16; y: 72; width: p.width - 32; height: p.height - 72 - 62; clip: true; boundsBehavior: Flickable.StopAtBounds; id: fm1; readonly property var de: wd.wifi.ligado ? wd.wifi.itens : []; model: de.length
        delegate: WItem { id: li; required property int index; readonly property var modelData: fm1.de[index] || fm1.de[fm1.de.length - 1] || ({}); width: ListView.view.width; icone: "wifi"; cor: "#B2387E"; nome: modelData.nome; ligado: modelData.em_uso; sub: modelData.sinal + "% de sinal" + (modelData.salva || !modelData.senha ? "" : " · com senha")
            WPilula { texto: li.modelData.em_uso ? "Sair" : "Conectar"; onTocou: { var r = li.modelData; if (r.em_uso) wd.wifiFaz("desconectar", {}); else if (r.senha && !r.salva) cx.aviso("Essa rede pede senha: por enquanto conecte pela caixinha antiga ou pelo app do PC"); else wd.wifiFaz("conectar", { nome: r.nome }) } } } }
    WPilula { enabled: !!wd.wifi.ligado; opacity: enabled ? 1 : .5; width: p.width - 32; height: 42; x: 16; anchors.bottom: parent.bottom; anchors.bottomMargin: 14; icone: "search"; texto: "Procurar redes"; onTocou: wd.wifiFaz("procurar", {}) } }
