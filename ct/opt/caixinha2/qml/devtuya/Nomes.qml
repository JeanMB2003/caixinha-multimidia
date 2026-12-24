import QtQuick
import ".."
import "../pecas"
import "Tipos.js" as T
// nome, comodo e outros jeitos de falar. Igual para aparelho, tecla e camera
Column { id: n; property alias nome: no.texto; property string area; property alias apelidos: ap.texto; property bool comArea: true; property bool comFala: true; property string dica: "Ex.: Varanda"; property string ref; property string dp; width: parent ? parent.width : 400; spacing: 8
    readonly property string de: visible && comFala ? dv.dono(ref, dp, [no.texto].concat(ap.texto.split(/[,;]/))) : ""
    function carrega(x) { no.texto = T.deFabrica(x.nome) ? "" : x.nome || ""; area = x.area || ""; ap.texto = (x.apelidos || []).join(", ") }
    function larga() { no.larga(); ap.larga() }
    Txt { text: "Nome"; tam: 14; opacity: .85 } Campo { id: no; width: parent.width; maximo: 60; dica: n.dica }
    Txt { visible: n.comArea; topPadding: 4; text: "Cômodo"; tam: 14; opacity: .85 } Comodo { visible: n.comArea; valor: n.area; usados: dv.usados; onMudou: v => n.area = v }
    Txt { visible: n.comFala; topPadding: 4; text: "Outros jeitos de falar, separados por vírgula"; tam: 14; opacity: .85 } Campo { id: ap; visible: n.comFala; width: parent.width; maximo: 120; dica: "Ex.: balcão, bancada" }
    Txt { visible: !!n.de; width: parent.width; wrapMode: Text.Wrap; tam: 13; color: "#FFC36B"; text: "Já é um nome de " + n.de + ". O Quíron vai perguntar qual das duas." } }
