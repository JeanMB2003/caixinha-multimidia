import QtQuick
import "Hora.js" as H
Item { id: p; Cartaz {}
    Column { anchors.centerIn: parent; spacing: -p.height * .02
        WTxt { anchors.horizontalCenter: parent.horizontalCenter; text: H.hm(raiz.agora, w.cfg.h24) + (w.cfg.segundos ? ":" + H.dois(raiz.agora.getSeconds()) : ""); t: Math.min(p.height * (w.cfg.data ? .7 : .86) / w.et, p.width / (w.cfg.segundos ? 3.9 : 2.6) / w.et, Math.min(p.height * (w.cfg.data ? .62 : .8), p.width / (w.cfg.segundos ? 4.4 : 2.9))); font.weight: w.solta ? Font.Normal : Font.ExtraLight; color: w.cfg.cor === "tema" && !w.solta ? w.tx : w.ac }
        WTxt { visible: !!w.cfg.data; anchors.horizontalCenter: parent.horizontalCenter; text: raiz.dia; color: w.solta ? w.ac : w.tx; t: Math.min(p.width * .94 / (text.length * .56) / w.et, 22, p.height * .12); font.weight: w.solta ? Font.DemiBold : Font.Light } } }
