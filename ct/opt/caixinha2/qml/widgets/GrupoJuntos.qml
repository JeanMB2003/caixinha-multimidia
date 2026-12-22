import QtQuick
import "Catalogo.js" as Cat
// varios widgets no mesmo cartao, com um risco entre eles; cada um recebe espaco conforme o tamanho natural dele, ou o que foi arrastado na divisa
Item { id: p; Cartaz {}
    readonly property var ms: w.cfg.membros || []
    readonly property bool lado: Cat.eixo(w.cfg, width, height)
    readonly property var partes: Cat.partilha(ms, lado, lado ? width : height, w.pesos)      // [comeco, tamanho] de cada um
    Repeater { model: p.ms.length; Item { id: c; required property int index; readonly property var m: p.ms[index] || ({ tipo: "", cfg: {} }); readonly property var q: p.partes[index] || [0, 1]
        x: p.lado ? q[0] : 12; y: p.lado ? 12 : q[0]; width: p.lado ? q[1] : p.width - 24; height: p.lado ? p.height - 24 : q[1]
        Miolo { anchors.fill: parent; nu: true; pretoDeFora: w.preto || w.claro; raio: 14; tipo: c.m.tipo; salvo: c.m.cfg; chave: c.m.uid || ""; vivo: w.vivo; amostra: w.amostra
            grava: (k, v) => w.muda("membros", p.ms.map((x, i) => i === c.index ? Object.assign({}, x, { cfg: Object.assign({}, x.cfg, { [k]: v }) }) : x)) }
        Rectangle { visible: c.index > 0; color: w.risco; width: p.lado ? 1 : parent.width; height: p.lado ? parent.height : 1; x: p.lado ? -11 : 0; y: p.lado ? 0 : -11 } } } }
