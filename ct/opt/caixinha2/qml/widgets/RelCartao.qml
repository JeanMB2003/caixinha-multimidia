import QtQuick
import "Hora.js" as H
Item { id: p; Cartaz {}
    Column { x: p.width * .08; anchors.verticalCenter: parent.verticalCenter
        Row { spacing: 6
            WTxt { id: g; text: H.hm(raiz.agora, w.cfg.h24); t: Math.min(p.height * .7 / w.et, p.width * .86 / (w.cfg.segundos ? 3.7 : 2.6) / w.et, Math.min(p.height * .42, p.width / 3.6) * (w.nu ? 1.2 : 1)); font.weight: Font.DemiBold }
            WTxt { visible: w.cfg.segundos; text: H.dois(raiz.agora.getSeconds()); t: g.t * .42; opacity: .7; anchors.baseline: g.baseline } }
        WTxt { visible: w.cfg.data; text: H.curta(raiz.agora); t: Math.min(p.width * .88 / (text.length * .56) / w.et, 18, p.height * .13); color: w.ac; font.weight: Font.Medium } } }
