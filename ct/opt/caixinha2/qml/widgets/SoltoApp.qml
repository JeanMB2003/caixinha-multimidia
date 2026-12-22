import QtQuick
import ".."
SoltoBase { id: s; readonly property var a: raiz.app(w.cfg.app); nome: a ? a.nome : "Removido"; opacity: a ? 1 : .5
    Bolinha { id: bo; opacity: abertura.esconde(w.cfg.app, "ini") ? 0 : 1; ident: w.cfg.app; tam: s.bola }
    onTocou: if (a) { abertura.nasce(w.cfg.app, bo, "inicio"); raiz.abre(w.cfg.app, "cheia", 0, 0) } else cx.aviso("Esse app não está mais instalado") }
