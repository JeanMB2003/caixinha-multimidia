import QtQuick
Item { id: p; Cartaz {}
    Le { de: "bt"; cada: wd.bt.procurando ? 2500 : 5000 }
    WItem { x: 16; y: 10; width: p.width - 32; icone: "bluetooth"; nome: "Bluetooth"; ligado: !!wd.bt.ligado; sub: wd.bt.texto || "Desligado"; WChave { valor: !!wd.bt.ligado; onMudou: v => wd.ligaBt(v) } }
    ListView { x: 16; y: 72; width: p.width - 32; height: p.height - 72 - 62; clip: true; boundsBehavior: Flickable.StopAtBounds; id: fm1; readonly property var de: wd.bt.ligado ? wd.bt.itens : []; model: de.length
        delegate: WItem { id: li; required property int index; readonly property var modelData: fm1.de[index] || fm1.de[fm1.de.length - 1] || ({}); width: ListView.view.width; icone: "devices"; nome: modelData.nome || "Aparelho"; ligado: modelData.on; sub: modelData.on ? "Conectado" : modelData.novo ? "Por perto" : "Pareado"
            WPilula { texto: li.modelData.on ? "Sair" : li.modelData.novo ? "Parear" : "Conectar"; onTocou: wd.btFaz(li.modelData.on ? "desconectar" : li.modelData.novo ? "parear" : "conectar", li.modelData.mac) } } }
    WPilula { enabled: !!wd.bt.ligado; opacity: enabled ? 1 : .5; width: p.width - 32; height: 42; x: 16; anchors.bottom: parent.bottom; anchors.bottomMargin: 14; icone: "search"; texto: wd.bt.procurando ? "Procurando…" : "Procurar aparelhos"; onTocou: wd.btFaz("procurar", "") } }
