import QtQuick
Item { id: p; Cartaz {} Le { de: "uso"; cada: 4000 }
    Barras { x: 18; width: p.width - 36; anchors.verticalCenter: parent.verticalCenter; lh: Math.min(40, (p.height - 24) / 3); nome: 46; itens: wd.uso.itens.map(i => ({ n: i.n, v: i.v, t: i.v + "%", cor: i.cor })) } }
