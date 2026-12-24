import QtQuick
import ".."
import "Tipos.js" as T
// nome do aparelho. Com uma luz so, o comodo e os apelidos dela vem junto
Folha { id: f; property var a: ({}); readonly property bool varias: T.varias(a); readonly property bool comodo: !varias || a.tipo === "out"      // o "Outro" pode ser so um sensor: o comodo e do aparelho
    readonly property var dp: T.teclas(a).map(k => k.dp)
    titulo: comodo ? "Nome e cômodo" : "Nome do aparelho"
    function abre() { no.carrega(T.unica(a)); aberta = true }
    // o que o motor espera: com varias teclas cada uma tem o seu; com uma, o nome e o do aparelho
    function pedido(x) { const m = { ref: a.ref, nome: x.nome.trim(), pronto: true }; if (comodo) m.area = x.area; if (!varias) { m.teclas = {}; dp.forEach(d => m.teclas[d] = { nome: "", area: "", apelidos: x.apelidos }) } return m }
    Nomes { id: no; ref: f.a.ref || ""; comArea: f.comodo; comFala: !f.varias && f.dp.length > 0 }
    BotaoTexto { width: parent.width; destaque: true; texto: "Guardar"; enabled: !!no.nome.trim(); opacity: enabled ? 1 : .6; onTocou: { no.larga(); dv.configura(f.pedido(no)); f.aberta = false; cx.aviso("Nome guardado") } } }
