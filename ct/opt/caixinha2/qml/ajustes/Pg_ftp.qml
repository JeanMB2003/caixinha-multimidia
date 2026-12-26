import QtQuick
import "../arquivos" as Ar
Ar.RedeMiolo { onAbriu: q => { arq.vai(q); if (a.solto) a.fechou(); acoes.faz("abrir", "arquivos") } }
