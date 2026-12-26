// Informa aos apps o tamanho da tela (wl_output.mode). O QML do QtWayland nao tem como, e o Chromium fecha sem isso.
#include <QtWaylandCompositor/QWaylandCompositor>
#include <QtWaylandCompositor/QWaylandOutput>
#include <QtWaylandCompositor/QWaylandOutputMode>
extern "C" int cx_modo(QObject *o, int w, int h, int mhz)
{
    auto *c = qobject_cast<QWaylandCompositor *>(o);
    if (!c || !c->defaultOutput()) return 0;
    QWaylandOutputMode m(QSize(w, h), mhz);
    c->defaultOutput()->addMode(m, true);
    c->defaultOutput()->setCurrentMode(m);
    return 1;
}

// Uma tecla do teclado da tela, pelo mesmo caminho de um teclado fisico (e o que leva o Shift certo para os apps)
#include <QtCore/QCoreApplication>
#include <QtGui/QGuiApplication>
#include <QtGui/QKeyEvent>
#include <QtGui/QWindow>
static void manda(QWindow *w, QEvent::Type t, int key, Qt::KeyboardModifiers m, int scan, const QString &txt)
{
    QCoreApplication::postEvent(w, new QKeyEvent(t, key, m, scan, 0, 0, txt));
}
// caixa de texto em uso no segundo monitor (Main.qml, campoLa): o Qt so da foco a janela principal, entao a tecla vai direto a ela
static QObject *campoLa()
{
    for (QWindow *w : QGuiApplication::topLevelWindows())
        if (auto *r = w->property("raizItem").value<QObject *>()) {
            auto *c = r->property("campoLa").value<QObject *>();
            return c && c->property("visible").toBool() ? c : nullptr;
        }
    return nullptr;
}
extern "C" void cx_tecla(int scan, int shift, int key, const char *utf8)
{
    if (auto *c = campoLa()) { QCoreApplication::postEvent(c, new QKeyEvent(QEvent::KeyPress, key, shift ? Qt::ShiftModifier : Qt::NoModifier, scan, 0, 0, QString::fromUtf8(utf8))); return; }
    QWindow *w = QGuiApplication::focusWindow();
    if (!w && !QGuiApplication::topLevelWindows().isEmpty()) w = QGuiApplication::topLevelWindows().first();
    if (!w) return;
    const QString t = QString::fromUtf8(utf8);
    const Qt::KeyboardModifiers m = shift ? Qt::ShiftModifier : Qt::NoModifier;
    if (shift) manda(w, QEvent::KeyPress, Qt::Key_Shift, Qt::NoModifier, 50, QString());
    manda(w, QEvent::KeyPress, key, m, scan, t);
    manda(w, QEvent::KeyRelease, key, m, scan, t);
    if (shift) manda(w, QEvent::KeyRelease, Qt::Key_Shift, Qt::ShiftModifier, 50, QString());
}

// Ha quanto tempo ninguem toca, mexe o mouse ou digita (modo descanso: relogio/descanso.py)
#include <QtCore/QElapsedTimer>
static QElapsedTimer &cxRelogio()
{
    static QElapsedTimer t = [] { QElapsedTimer x; x.start(); return x; }();
    return t;
}
bool cxAtalho(int c, bool on, bool repete); // atalhos.cpp
void cxUsou() { cxRelogio().start(); }

// Toque: o QtWayland manda aos apps a posicao no item (o dobro, na nossa escala). Aqui vai a posicao certa.
#include <QtCore/QMap>
#include <QtGui/QPointingDevice>
#include <QtGui/QTouchEvent>
#include <QtWaylandCompositor/QWaylandQuickItem>
#include <QtWaylandCompositor/QWaylandSeat>
#include <QtWaylandCompositor/QWaylandSurface>
class Toque : public QObject
{
    QMap<int, int> dedos; // dedo do Qt -> numero baixo (0, 1, 2...) que os apps esperam
    int numero(int id)
    {
        if (!dedos.contains(id)) {
            int n = 0;
            while (dedos.values().contains(n)) ++n;
            dedos.insert(id, n);
        }
        return dedos.value(id);
    }
public:
    using QObject::QObject;
    bool eventFilter(QObject *o, QEvent *e) override
    {
        const auto t = e->type();
        if (o->isWindowType() && (t == QEvent::TouchBegin || t == QEvent::TouchUpdate || t == QEvent::MouseButtonPress || t == QEvent::MouseMove || t == QEvent::Wheel || t == QEvent::KeyPress)) cxUsou();
        if (o->isWindowType() && (t == QEvent::KeyPress || t == QEvent::KeyRelease)) { // teclado ligado na caixinha
            auto *k = static_cast<QKeyEvent *>(e);
            if (cxAtalho(int(k->nativeScanCode()) - 8, t == QEvent::KeyPress, k->isAutoRepeat())) return true;
        }
        if (t == QEvent::HoverEnter || t == QEvent::HoverMove) { // mesma falha com o mouse passando por cima
            auto *it = qobject_cast<QWaylandQuickItem *>(o);
            if (!it || !it->surface() || !it->inputEventsEnabled()) return false;
            auto *h = static_cast<QHoverEvent *>(e);
            if (h->pointingDevice() && h->pointingDevice()->type() == QInputDevice::DeviceType::TouchScreen) return true;
            it->surface()->compositor()->defaultSeat()->sendMouseMoveEvent(it->view(), it->mapToSurface(h->position()), it->mapToScene(h->position()));
            return true;
        }
        if (t != QEvent::TouchBegin && t != QEvent::TouchUpdate && t != QEvent::TouchEnd && t != QEvent::TouchCancel) return false;
        auto *item = qobject_cast<QWaylandQuickItem *>(o);
        if (!item || !item->surface() || !item->touchEventsEnabled()) return false;
        QWaylandSurface *s = item->surface();
        QWaylandSeat *seat = s->compositor()->defaultSeat();
        if (t == QEvent::TouchCancel) {
            seat->sendTouchCancelEvent(s->client());
            dedos.clear();
            return true;
        }
        auto *te = static_cast<QTouchEvent *>(e);
        if (t == QEvent::TouchBegin) {
            if (te->points().isEmpty() || !s->inputRegionContains(item->mapToSurface(te->points().first().position()))) {
                e->ignore();
                return true;
            }
            if (item->focusOnClick() && !qobject_cast<QWaylandQuickItem *>(item->parentItem())) item->takeFocus(seat);
        }
        e->accept();
        for (const QEventPoint &p : te->points()) {
            const auto st = p.state();
            if (st == QEventPoint::Stationary) continue;
            const int n = numero(p.id());
            seat->sendTouchPointEvent(s, n, item->mapToSurface(p.position()),
                                      st == QEventPoint::Pressed ? Qt::TouchPointPressed : st == QEventPoint::Released ? Qt::TouchPointReleased : Qt::TouchPointMoved);
            if (st == QEventPoint::Released) dedos.remove(p.id());
        }
        seat->sendTouchFrameEvent(s->client());
        return true;
    }
};
extern "C" long long cx_parado() { return cxRelogio().elapsed(); }
extern "C" void cx_toque() { qApp->installEventFilter(new Toque(qApp)); }
