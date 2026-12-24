import QtQuick
// o app Casa: abre em "Tudo", ou direto num aparelho
PaginaDeck { property string luz; solta: true; Component.onCompleted: { painel.tela = "lista"; if (luz) painel.abre(luz) } }
