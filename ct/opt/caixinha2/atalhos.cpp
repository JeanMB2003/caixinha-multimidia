// Teclas da caixinha: Windows, Alt+Tab, volume, brilho... Valem no teclado ligado nela e no do PC, dentro de qualquer app.
// Aqui so vira o nome da acao; quem faz e a lista unica (acoes/lista.py).
#include <QtCore/QMap>
#include <QtCore/QMetaObject>
#include <QtCore/QPointer>
#include <QtCore/QSet>
#include <QtCore/QVariant>
#include <QtQuick/QQuickItem>

static QPointer<QQuickItem> raiz;
void cxAtalhosDe(QQuickItem *r) { raiz = r; }

static void faz(const char *nome, const char *valor = "")
{
    QMetaObject::invokeMethod(raiz, "atalho", Qt::QueuedConnection, Q_ARG(QVariant, QString::fromLatin1(nome)), Q_ARG(QVariant, QString::fromLatin1(valor)));
}

// c: codigo do Linux (evdev). true = a tecla e da caixinha, o app nao recebe
bool cxAtalho(int c, bool on, bool repete)
{
    if (!raiz) return false;
    enum { ESC = 1, TAB = 15, CTRL = 29, SHIFT = 42, SHIFT2 = 54, ALT = 56, F4 = 62, CTRL2 = 97, WIN = 125, WIN2 = 126 };
    static QSet<int> baixo, minhas;
    static bool so = false, trocando = false;   // so: a tecla Windows desceu e nada mais foi apertado
    if (on) baixo.insert(c); else baixo.remove(c);
    const bool win = baixo.contains(WIN) || baixo.contains(WIN2), alt = baixo.contains(ALT), ctrl = baixo.contains(CTRL) || baixo.contains(CTRL2),
               shift = baixo.contains(SHIFT) || baixo.contains(SHIFT2);
    if (c == WIN || c == WIN2) {
        if (on && !repete) so = true;
        if (!on && so) { so = false; faz("gaveta"); }
        return true;
    }
    if (on) so = false;
    if (!on) {
        if (c == ALT && trocando) { trocando = false; faz("trocafim"); }
        return minhas.remove(c);
    }
    auto meu = [&](const char *nome, const char *valor = "", bool pode = false) {
        minhas.insert(c);
        if (!repete || pode) faz(nome, valor);
        return true;
    };
    switch (c) {
    case 113: return meu("mudo");
    case 114: return meu("volume", "-5", true);
    case 115: return meu("volume", "+5", true);
    case 224: return meu("brilho", "-5", true);
    case 225: return meu("brilho", "+5", true);
    case 164: return meu("play");
    case 200: return meu("tocar");
    case 201: case 166: return meu("pausar");
    case 163: return meu("proxima");
    case 165: return meu("anterior");
    case 99: return meu("foto_tela");
    }
    if (alt && c == TAB) { trocando = true; return meu(shift ? "trocavolta" : "troca", "", true); }
    if (alt && c == F4) return meu("fechar");
    static const QMap<int, const char *> comWin = {{32, "inicio"}, {30, "central"}, {49, "avisos"}, {23, "ajustes"}, {37, "kronos"}, {31, "busca"}, {38, "descanso"},
                                                   {103, "cheia"}, {108, "minimizar"}, {105, "cima"}, {106, "baixo"}, {47, "janela"}};
    if (win) return comWin.contains(c) ? meu(comWin[c]) : meu("");
    if (ctrl && alt && c == 35) return meu("inicio");
    if (ctrl && alt && c == 49) return meu("central");
    if (c == ESC && raiz->property("sobreposto").toBool()) return meu("escapa");
    return false;
}
