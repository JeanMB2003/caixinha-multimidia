import QtQuick
import ".."
import "../pecas"
import "../paginas"
import "../barras"
// tocar abre as informacoes do app, e nao o app
Caixa { Repeater { model: raiz.apps; Lin { required property var modelData; ident: modelData.id; nome: modelData.nome; sub: pgm.preso(modelData.id) ? "App do sistema" : "Instalado pela Loja"; seta: true; onTocou: { raiz.appInfo = modelData.id; a.vai("app") } } } }
