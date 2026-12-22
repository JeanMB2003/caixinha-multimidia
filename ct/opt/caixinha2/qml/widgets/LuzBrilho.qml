import QtQuick
import ".."
Item { id: p; Cartaz {}
    readonly property var a: raiz.aparelhos[(w.cfg.aparelho || (w.cfg.aparelhos || [])[0])] || null
    Rectangle { x: 18; y: 18; width: 44; height: 44; radius: 22; color: p.a && p.a.on ? w.ac : w.leve
        Text { anchors.centerIn: parent; text: p.a ? p.a.ic : "?"; font.family: "Material Design Icons"; font.pixelSize: 24; color: p.a && p.a.on ? w.sobreAc : w.tx } }
    Column { x: 76; width: p.width - 76 - 84; y: 40 - height / 2
        WTxt { width: parent.width; text: p.a ? p.a.nome : "Escolha um aparelho"; t: 16; font.weight: Font.DemiBold }
        WTxt { width: parent.width; text: p.a ? p.a.estado + (p.a.on && p.a.brilho ? " · " + p.a.brilho + "%" : "") : ""; t: 13; opacity: .75 } }
    WChave { visible: !!p.a; anchors.right: parent.right; anchors.rightMargin: 18; y: 26; valor: !!p.a && p.a.on; onMudou: raiz.tocaAparelho((w.cfg.aparelho || (w.cfg.aparelhos || [])[0])) }
    WIcone { visible: ln.visible; text: "light_mode"; tam: 20; x: 20; height: 40; anchors.bottom: parent.bottom; anchors.bottomMargin: 12 }
    WTxt { visible: !!p.a && !p.a.regula; text: "Esta luz não tem brilho regulável"; t: 13; opacity: .7; x: 20; width: p.width - 40; anchors.bottom: parent.bottom; anchors.bottomMargin: 22 }
    WLinha { id: ln; visible: !!p.a && p.a.regula; x: 58; width: p.width - 82; anchors.bottom: parent.bottom; anchors.bottomMargin: 12; aoVivo: false; valor: p.a && p.a.on ? p.a.brilho / 100 : 0; onMudou: v => wd.brilhoLuz((w.cfg.aparelho || (w.cfg.aparelhos || [])[0]), Math.round(v * 100)) } }
