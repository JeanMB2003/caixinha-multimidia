import QtQuick
Item { id: p; Cartaz {}
    Le { de: "bt"; cada: 6000 } Le { de: "wifi"; cada: 20000 }
    Timer { interval: 15000; repeat: true; triggeredOnStart: true; running: w.vivo; onTriggered: wd.leBrilho() }
    component Barra: Item { id: b; property string icone; property real valor; signal mudou(real v); width: p.width - 36; height: 44
        WIcone { text: b.icone; tam: 21; height: 44 } WLinha { x: 38; y: 2; width: b.width - 38 - 56; valor: b.valor; onMudou: v => b.mudou(v) }
        WTxt { text: Math.round(b.valor * 100) + "%"; t: 14; anchors.right: parent.right; height: 44; verticalAlignment: Text.AlignVCenter } }
    WTxt { x: 18; y: 14; text: "Caixinha"; t: 16; font.weight: Font.DemiBold }
    Flickable { x: 18; y: 46; width: p.width - 36; height: p.height - 58; contentHeight: co.height; clip: true; interactive: contentHeight > height + 1; boundsBehavior: Flickable.StopAtBounds
        Column { id: co; width: parent.width; spacing: 4
            WItem { width: parent.width; icone: "bluetooth"; nome: "Bluetooth"; ligado: !!wd.bt.ligado; sub: wd.bt.texto || (wd.bt.ligado ? "Ligado" : "Desligado"); WChave { valor: !!wd.bt.ligado; onMudou: v => wd.ligaBt(v) } }
            WItem { width: parent.width; icone: "wifi"; cor: "#1F9D63"; nome: "Wi-Fi"; ligado: !!wd.wifi.ligado; sub: wd.wifi.falta || wd.wifi.rede || (wd.wifi.ligado ? "Ligado" : "Desligado"); WChave { visible: !!wd.wifi.tem; valor: !!wd.wifi.ligado; onMudou: v => wd.wifiFaz("ligar", { valor: v }) } }
            Barra { icone: cx.volume ? "volume_up" : "volume_off"; valor: cx.volume / 100; onMudou: v => cx.mudaVolume(Math.round(v * 100)) }
            Barra { visible: wd.brilho >= 0; icone: "light_mode"; valor: Math.max(0, wd.brilho) / 100; onMudou: v => wd.poeBrilho(Math.round(v * 100)) } } } }
