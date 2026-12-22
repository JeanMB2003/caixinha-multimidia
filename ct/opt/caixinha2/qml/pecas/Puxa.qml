import QtQuick
// pede uma leitura enquanto a pagina esta aberta
Timer { property var f; property int cada: 5000; interval: cada; repeat: true; running: true; triggeredOnStart: true; onTriggered: f() }
