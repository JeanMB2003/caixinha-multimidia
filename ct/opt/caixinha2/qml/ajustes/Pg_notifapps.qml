import QtQuick
import ".."
import "../pecas"
import "../paginas"
import "../barras"
Column { id: p; spacing: 12; readonly property var l: Object.keys(aj.v.notif_apps).sort()
    Txt { visible: !p.l.length; width: parent.width; wrapMode: Text.Wrap; maximumLineCount: 4; opacity: .75; text: "Cada app entra aqui quando mandar o primeiro aviso." }
    Caixa { visible: p.l.length > 0; Repeater { model: p.l; Column { id: q; required property string modelData; readonly property var ap: raiz.apps.find(x => x.nome === modelData); width: parent.width; Lin { risco: q.y > 1; ident: q.ap ? q.ap.id : ""; icone: q.ap ? "" : "notifications"; nome: q.modelData }
        Fichas { bottomPadding: 10; opcoes: [["tudo", "Mostrar"], ["central", "Só guardar"], ["nada", "Nada"]]; valor: aj.v.notif_apps[q.modelData]; onMudou: v => { var m = Object.assign({}, aj.v.notif_apps); m[q.modelData] = v; aj.muda("notif_apps", m) } } } } } }
