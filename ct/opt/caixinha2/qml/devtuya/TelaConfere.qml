import QtQuick
import ".."
import "../pecas"
import "Tipos.js" as T
// substituir, passo 3: conferir, testar e trocar
Tela { id: s; titulo: "Confira a troca"; readonly property var t: dv.tr; readonly property var a: dv.alvo; property var mapa: ({}); readonly property string doMotor: JSON.stringify(t.mapa || {}); onDoMotorChanged: mapa = JSON.parse(doMotor); Component.onCompleted: mapa = JSON.parse(doMotor)
    readonly property var luzes: a.tipo === "out" ? [] : a.luzes || []; readonly property var unica: luzes.length === 1 ? luzes[0] : a; readonly property var novas: t.teclas || []; readonly property bool escolheTecla: luzes.length > 1 || novas.length > 1
    readonly property bool repete: { const u = luzes.map(l => mapa[l.num]).filter(d => !!d); return u.some((d, i) => u.indexOf(d) !== i) }
    readonly property string tecla: luzes.length ? mapa[luzes[0].num] || "" : novas[0] || ""; readonly property var falta: (t.falta || []).map(k => ({ brilho: "brilho", tom: "tom de branco", cor: "cor", consumo: "medidor de consumo" })[k] || k)
    botao: "Trocar"; vale: !!t.ligado && !repete; onConfirmou: dt.faz("troca", { mapa: mapa })
    Passos { feito: 3 }
    Rectangle { width: parent.width; height: 132; radius: 22; color: Qt.rgba(1, 1, 1, .08)
        Lado { x: 0; tipo: "out"; ic: T.tipo(s.a.tipo)[1]; nome: s.unica.nome || ""; e: T.estado(s.a) } Icone { anchors.centerIn: parent; text: "arrow_forward"; tam: 30 } Lado { x: parent.width - width; tipo: s.t.tipo || "out"; ic: T.tipo(s.t.tipo)[1]; nome: s.t.nome || ""; e: T.estado(s.t) } }
    Recado { visible: !!s.t.ligado && s.falta.length > 0; titulo: "O novo não tem " + s.falta.join(" nem "); texto: s.falta.indexOf("cor") >= 0 ? "Pedir uma cor para esta luz vai parar de funcionar. O resto continua." : "O resto continua funcionando." }
    Recado { visible: !!s.t.ligado && s.novas.length < s.luzes.length; titulo: "O novo tem " + T.contaTeclas(s.novas.length) + ", e aqui são " + s.luzes.length + " luzes"; texto: "Escolha qual luz fica sem tecla. Ela não some: espera uma tecla." }
    Secao { visible: tk.visible; texto: "Qual tecla nova acende cada luz?" }
    Caixa { id: tk; visible: !!s.t.ligado && s.escolheTecla && s.luzes.length > 0
        Repeater { model: s.luzes.length; Column { id: lz; required property int index; readonly property var q: s.luzes[index] || ({}); width: parent.width; spacing: 8; topPadding: 10; bottomPadding: 12
            Txt { width: parent.width; text: lz.q.nome || ""; tam: 16; font.weight: Font.DemiBold }
            Fichas { opcoes: s.novas.map(d => [d, "Tecla " + d]).concat([["", "Sem tecla"]]); valor: s.mapa[lz.q.num] || ""; onMudou: v => { const m = Object.assign({}, s.mapa); m[lz.q.num] = v; s.mapa = m } } } } }
    Recado { visible: s.repete; tom: "#E5534B"; icone: "error_outline"; titulo: "Duas luzes na mesma tecla"; texto: "Escolha uma tecla diferente para cada luz." }
    Caixa {
        Lin { visible: s.luzes.length < 2 && !!s.tecla; icone: "touch_app"; cor: "#6a5ae0"; nome: "Teste antes de trocar"; sub: "Ligou o aparelho certo?"; Chave { enabled: !!s.t.ligado; valor: (s.t.acesas || []).indexOf(s.tecla) >= 0; onMudou: v => dt.faz("prova", { dp: s.tecla, v: v }) } }
        Lin { icone: "check"; cor: "#2FA866"; nome: "Continua igual"; sub: s.luzes.length > 1 ? "Os nomes, os cômodos e a voz de todas as luzes" : "Nome “" + (s.unica.nome || "") + "”" + (s.unica.area ? ", cômodo " + s.unica.area : "") + " e voz" }
        Lin { visible: (s.t.tem || []).length > 0; icone: "light_mode"; nome: "O novo faz"; sub: (s.t.tem || []).join(", ") } }
    component Lado: Column { id: l; property string tipo; property string ic; property string nome; property var e: ({}); anchors.verticalCenter: parent.verticalCenter; width: parent.width / 2 - 24; spacing: 5
        Rectangle { anchors.horizontalCenter: parent.horizontalCenter; width: 40; height: 40; radius: 20; color: T.tipo(l.tipo)[2]; Icone { anchors.centerIn: parent; text: l.ic; tam: 22 } }
        Txt { x: 8; width: parent.width - 16; horizontalAlignment: Text.AlignHCenter; tam: 16; font.weight: Font.DemiBold; text: l.nome }
        Row { anchors.horizontalCenter: parent.horizontalCenter; spacing: 7; Rectangle { width: 10; height: 10; radius: 5; color: l.e.cor || "transparent"; anchors.verticalCenter: parent.verticalCenter } Txt { tam: 13; opacity: .8; text: l.e.texto || "" } } } }
