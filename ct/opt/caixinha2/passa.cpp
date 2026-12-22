// Efeito ao passar o mouse: um so para a caixinha inteira. Acha o botao que esta embaixo do ponteiro e avisa a tela
// (raiz.sobMouse); quem desenha e qml/Passa.qml. Dedo nao tem "passar por cima": tocar apaga o efeito.
#include <QtCore/QMetaMethod>
#include <QtCore/QPointer>
#include <QtCore/QTimer>
#include <QtGui/QMouseEvent>
#include <QtGui/QPointingDevice>
#include <QtQuick/QQuickItem>
#include <QtQuick/QQuickWindow>
#include <algorithm>

namespace {
struct Abre : QObject { using QObject::isSignalConnected; };
bool ligado(QObject *o, const char *sinal)
{
    const int i = o->metaObject()->indexOfSignal(sinal);
    return i >= 0 && (o->*(&Abre::isSignalConnected))(o->metaObject()->method(i));
}
// o primeiro item que receberia o clique; botao de verdade ou nada
bool procura(QQuickItem *i, const QPointF &p, QQuickItem *&achou)
{
    if (!i->isVisible() || !i->isEnabled()) return false;
    const bool dentro = i->contains(p);
    if (i->clip() && !dentro) return false;
    QList<QQuickItem *> f = i->childItems();
    std::stable_sort(f.begin(), f.end(), [](QQuickItem *a, QQuickItem *b) { return a->z() < b->z(); });
    for (auto it = f.rbegin(); it != f.rend(); ++it)
        if ((*it)->z() >= 0 && procura(*it, (*it)->mapFromItem(i, p), achou)) return true;
    // item comum que so escuta gestos (um widget do inicio) nao tapa o botao que esta atras dele
    const QByteArray tipo = i->metaObject()->className();
    if (dentro && i->acceptedMouseButtons() != Qt::NoButton && tipo != "QQuickItem" && !tipo.startsWith("QQuickItem_QML")) {
        if (i->inherits("QQuickMouseArea") && (i->acceptedMouseButtons() & Qt::LeftButton) && (i->height() <= 130 || (i->width() <= 220 && i->height() <= 220))
            && ligado(i, "clicked(QQuickMouseEvent*)")) // barra de arrastar, pilula e fundo so ouvem "pressed": ficam quietos
            achou = i;
        return true;
    }
    for (auto it = f.rbegin(); it != f.rend(); ++it)
        if ((*it)->z() < 0 && procura(*it, (*it)->mapFromItem(i, p), achou)) return true;
    return false;
}
class Passa : public QObject
{
    QQuickWindow *w;
    QPointer<QQuickItem> raiz, agora;
    QTimer t;
    QPointF p;
    void poe(QQuickItem *i)
    {
        if (i == agora) return;
        agora = i;
        raiz->setProperty("sobMouse", QVariant::fromValue(i));
    }
public:
    Passa(QQuickWindow *j, QQuickItem *r) : QObject(j), w(j), raiz(r)
    {
        t.setSingleShot(true);
        connect(&t, &QTimer::timeout, this, [this] {
            if (!raiz) return;
            QQuickItem *a = nullptr;
            procura(w->contentItem(), p, a);
            poe(a);
        });
        w->installEventFilter(this);
    }
    bool eventFilter(QObject *, QEvent *e) override
    {
        if (!raiz) return false;
        switch (e->type()) {
        case QEvent::MouseMove: {
            auto *m = static_cast<QMouseEvent *>(e);
            if (m->pointingDevice() && m->pointingDevice()->type() == QInputDevice::DeviceType::TouchScreen) break;
            if (m->buttons()) break; // arrastando
            p = m->scenePosition();
            if (!t.isActive()) t.start(24);
            break;
        }
        case QEvent::Wheel: case QEvent::MouseButtonRelease: t.start(260); break; // o que esta embaixo pode ter mudado
        case QEvent::TouchBegin: case QEvent::Leave: t.stop(); poe(nullptr); break;
        default: break;
        }
        return false;
    }
};
}
void cxPassaDe(QQuickItem *raiz) { new Passa(raiz->window(), raiz); }
