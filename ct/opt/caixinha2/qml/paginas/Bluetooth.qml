import QtQuick
import ".."
import "../pecas"
Column { spacing: 12
    Puxa { cada: wd.bt.procurando ? 2500 : 5000; f: () => wd.le("bt") }
    Caixa { Lin { icone: "bluetooth"; cor: "#2563D9"; nome: "Bluetooth"; sub: wd.bt.texto || (wd.bt.ligado ? "Ligado" : "Desligado"); Chave { valor: !!wd.bt.ligado; onMudou: v => wd.ligaBt(v) } } }
    Rotulo { visible: !!wd.bt.ligado; text: "Aparelhos"; BotaoTexto { height: 40; texto: wd.bt.procurando ? "Procurando…" : "Procurar"; onTocou: wd.btFaz("procurar", "") } }
    Caixa { visible: !!wd.bt.ligado && r.count > 0
        Repeater { id: r; readonly property var de: wd.bt.ligado ? wd.bt.itens : []; model: de.length
            Lin { id: li; required property int index; readonly property var modelData: r.de[index] || r.de[r.de.length - 1] || ({}); icone: "devices"; cor: modelData.on ? "#B2387E" : "#5F5A60"; nome: modelData.nome || "Aparelho"; sub: modelData.on ? "Conectado" : modelData.novo ? "Por perto" : "Pareado"
                BotaoTexto { visible: !li.modelData.novo; height: 40; texto: "Esquecer"; onTocou: raiz.pergunta("Esquecer " + li.nome + "?", "Para usar de novo vai ser preciso parear.", "Esquecer", () => wd.btFaz("esquecer", li.modelData.mac)) }
                BotaoTexto { height: 40; destaque: !li.modelData.on; texto: li.modelData.on ? "Sair" : li.modelData.novo ? "Parear" : "Conectar"; onTocou: { wd.btFaz(li.modelData.on ? "desconectar" : li.modelData.novo ? "parear" : "conectar", li.modelData.mac); cx.aviso("Só um instante…") } } } } } }
