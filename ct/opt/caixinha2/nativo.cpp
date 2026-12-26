// Partes que nao podem passar pelo Python: video das cameras, teclado/mouse do PC e a tela ao vivo para o PC.
#include <gio/gio.h> // antes do Qt: os dois usam a palavra "signals"
#include <QtGui/QStyleHints>
#include <QtCore/QCoreApplication>
#include <QtCore/QFile>
#include <QtCore/QJsonArray>
#include <QtCore/QJsonDocument>
#include <QtCore/QMap>
#include <QtCore/QMimeData>
#include <QtCore/QMutex>
#include <QtCore/QPointer>
#include <QtCore/QThread>
#include <QtCore/QTimer>
#include <QtGui/QClipboard>
#include <QtGui/QGuiApplication>
#include <QtGui/QMouseEvent>
#include <QtGui/QOpenGLContext>
#include <QtGui/QOpenGLExtraFunctions>
#include <QtGui/QWheelEvent>
#include <QtMultimedia/QVideoFrame>
#include <QtMultimedia/QVideoSink>
#include <QtNetwork/QLocalServer>
#include <QtNetwork/QLocalSocket>
#include <QtQml/qqml.h>
#include <QtQuick/QQuickItem>
#include <QtQuick/QQuickWindow>
#include <QtWaylandCompositor/QWaylandBufferRef>
#include <QtWaylandCompositor/QWaylandClient>
#include <QtWaylandCompositor/QWaylandCompositor>
#include <QtWaylandCompositor/QWaylandQuickItem>
#include <QtWaylandCompositor/QWaylandSeat>
#include <QtWaylandCompositor/QWaylandOutput>
#include <QtWaylandCompositor/QWaylandSurface>
#include <QtWaylandCompositor/QWaylandView>
#include <QtWaylandCompositor/private/qwaylandkeyboard_p.h>
#include <QtWaylandCompositor/private/qwaylandcompositor_p.h>
#define private public // o texto copiado nos apps fica guardado aqui e o Qt nao tem outra porta para ler
#include <QtWaylandCompositor/private/qwldatadevicemanager_p.h>
#undef private
#include <atomic>
#include <memory>
#include <condition_variable>
#include <cstring>
#include <gst/app/gstappsink.h>
#include <gst/gst.h>
#include <gst/video/video.h>
#include <mutex>
#include <poll.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/un.h>
#include <thread>
#include <unistd.h>
#include <vector>
#include <xkbcommon/xkbcommon-compose.h>
#include <xkbcommon/xkbcommon.h>

void cxUsou(); // tela.cpp
bool cxAtalho(int c, bool on, bool repete); // atalhos.cpp
void cxAtalhosDe(QQuickItem *raiz);
void cxPassaDe(QQuickItem *raiz); // passa.cpp

// ---------------------------------------------------------------- cameras: um video por endereco, dividido por todas as telas
class Camera;
static std::atomic<bool> placaPronta{false}; // ligar o decodificador da placa leva mais de 1 s: e feito fora da linha da tela (cx_registra)
class Fonte : public QObject
{
    Q_OBJECT
public:
    static Fonte *de(const QString &u)
    {
        static QMap<QString, Fonte *> todas;
        auto *&f = todas[u];
        if (!f) f = new Fonte(u);
        return f;
    }
    void usa(Camera *c)
    {
        if (!donos.contains(c)) donos.append(c);
        fim.stop();
        if (!pipe) { if (!placaPronta) denovo.start(50); else if (*fechando > 0) denovo.start(300); else abre(); }
    }
    void solta(Camera *c)
    {
        donos.removeAll(c);
        if (donos.isEmpty()) fim.start(60000); // voltar logo para a camera e na hora
    }
    QVideoFrame ultimo;
signals:
    void chegou();
private:
    explicit Fonte(const QString &u) : QObject(qApp), url(u)
    {
        fim.setSingleShot(true);
        denovo.setSingleShot(true);
        connect(&fim, &QTimer::timeout, this, [this] { fecha(); });
        connect(&denovo, &QTimer::timeout, this, [this] {
            if (donos.isEmpty() || pipe) return;
            if (!placaPronta) denovo.start(50);
            else if (*fechando > 0) denovo.start(500); // a tentativa anterior ainda esta saindo: abrir outra por cima enche a memoria da placa
            else abre();
        });
        connect(&vigia, &QTimer::timeout, this, &Fonte::confere);
        vigia.start(500);
    }
    static GstPadProbeReturn ateChave(GstPad *, GstPadProbeInfo *i, gpointer t0)
    {
        auto *b = GST_PAD_PROBE_INFO_BUFFER(i); // sem quadro-chave a imagem sai verde
        if (b && GST_BUFFER_FLAG_IS_SET(b, GST_BUFFER_FLAG_DELTA_UNIT) && g_get_monotonic_time() - *static_cast<gint64 *>(t0) < 6000000) return GST_PAD_PROBE_DROP;
        return GST_PAD_PROBE_REMOVE;
    }
    static void elemento(GstBin *, GstBin *, GstElement *e, gpointer)
    {
        auto *f = gst_element_get_factory(e);
        if (!f || !gst_element_factory_list_is_type(f, GST_ELEMENT_FACTORY_TYPE_DECODER | GST_ELEMENT_FACTORY_TYPE_MEDIA_VIDEO)) return;
        const char *k = gst_element_factory_get_metadata(f, GST_ELEMENT_METADATA_KLASS);
        if (!k || !strstr(k, "Decoder") || !strstr(k, "Video")) return;
        qInfo("camera: decodificador %s", gst_plugin_feature_get_name(GST_PLUGIN_FEATURE(f)));
        if (auto *p = gst_element_get_static_pad(e, "sink")) {
            auto *t = g_new(gint64, 1);
            *t = g_get_monotonic_time();
            gst_pad_add_probe(p, GST_PAD_PROBE_TYPE_BUFFER, ateChave, t, g_free);
            gst_object_unref(p);
        }
    }
    // comeco do video sem todas as partes: o que falta vem zerado, e zero em cor e verde vivo
    static bool verde(const GstVideoFrame &v, int w, int h)
    {
        int n = 0;
        for (int y = 0; y < 12; ++y)
            for (int x = 0; x < 12; ++x) {
                const auto *c = static_cast<const uchar *>(GST_VIDEO_FRAME_PLANE_DATA(&v, 1)) + (h / 2 * (2 * y + 1) / 24) * GST_VIDEO_FRAME_PLANE_STRIDE(&v, 1) + (w / 2 * (2 * x + 1) / 24) * 2;
                n += c[0] < 12 && c[1] < 12;
            }
        return n > 3;
    }
    static GstFlowReturn quadro(GstAppSink *a, gpointer eu)
    {
        auto *f = static_cast<Fonte *>(eu);
        GstSample *s = gst_app_sink_pull_sample(a);
        if (!s) return GST_FLOW_OK;
        GstVideoInfo in;
        GstVideoFrame v;
        if (gst_video_info_from_caps(&in, gst_sample_get_caps(s)) && gst_video_frame_map(&v, &in, gst_sample_get_buffer(s), GST_MAP_READ)) {
            const int w = in.width, h = in.height;
            if (g_get_monotonic_time() - f->desde < 8000000 && verde(v, w, h)) {
                gst_video_frame_unmap(&v);
                gst_sample_unref(s);
                return GST_FLOW_OK;
            }
            QVideoFrame q(QVideoFrameFormat(QSize(w, h), QVideoFrameFormat::Format_NV12));
            if (q.map(QVideoFrame::WriteOnly)) {
                for (int p = 0; p < 2; ++p)
                    for (int y = 0; y < (p ? (h + 1) / 2 : h); ++y)
                        memcpy(q.bits(p) + y * q.bytesPerLine(p), static_cast<const uchar *>(GST_VIDEO_FRAME_PLANE_DATA(&v, p)) + y * GST_VIDEO_FRAME_PLANE_STRIDE(&v, p), p ? (w + 1) / 2 * 2 : w);
                q.unmap();
                f->tranca.lock();
                const bool avisa = !f->novo.isValid();
                f->novo = q;
                f->tranca.unlock();
                if (avisa) QMetaObject::invokeMethod(f, &Fonte::entrega, Qt::QueuedConnection);
            }
            gst_video_frame_unmap(&v);
        }
        gst_sample_unref(s);
        return GST_FLOW_OK;
    }
    void entrega()
    {
        tranca.lock();
        QVideoFrame q = novo;
        novo = QVideoFrame();
        tranca.unlock();
        if (!pipe || !q.isValid()) return;
        ultimo = q;
        chegouUm = true;
        visto = g_get_monotonic_time();
        emit chegou();
    }
    void abre()
    {
        GError *e = nullptr;
        // na placa (H.264, depois H.265); se nenhum servir, pelo processador. Fica no que funcionou
        static const char *meio[] = {"encoding-name=H264 ! rtph264depay ! h264parse ! nvh264dec name=d", "encoding-name=H265 ! rtph265depay ! h265parse ! nvh265dec name=d", nullptr};
        const QByteArray m = meio[modo] ? QByteArray("application/x-rtp,media=video,") + meio[modo] : QByteArray("application/x-rtp,media=video ! decodebin force-sw-decoders=true ! videoconvert");
        pipe = gst_parse_launch(("rtspsrc name=o latency=120 protocols=tcp drop-on-latency=true tcp-timeout=5000000 teardown-timeout=300000000 ! " + m + " ! video/x-raw,format=NV12 ! appsink name=s max-buffers=2 drop=true sync=false").constData(), &e);
        if (e) { qWarning("camera: %s", e->message); g_error_free(e); }
        if (!pipe) return;
        g_signal_connect(pipe, "deep-element-added", G_CALLBACK(elemento), nullptr);
        if (GstElement *d = gst_bin_get_by_name(GST_BIN(pipe), "d")) { elemento(nullptr, nullptr, d, nullptr); gst_object_unref(d); }
        GstElement *o = gst_bin_get_by_name(GST_BIN(pipe), "o"), *s = gst_bin_get_by_name(GST_BIN(pipe), "s");
        g_object_set(o, "location", url.toUtf8().constData(), nullptr);
        GstAppSinkCallbacks cb = {};
        cb.new_sample = quadro;
        gst_app_sink_set_callbacks(GST_APP_SINK(s), &cb, this, nullptr);
        gst_object_unref(o);
        gst_object_unref(s);
        chegouUm = false;
        visto = g_get_monotonic_time() + 4000000; // abrir pode demorar um pouco mais
        desde = g_get_monotonic_time();
        gst_element_set_state(pipe, GST_STATE_PLAYING);
    }
    void fecha(bool caiu = false)
    {
        if (!pipe) return;
        GstElement *p = pipe;
        pipe = nullptr;
        if (caiu) ultimo = QVideoFrame(); // parou por falta de uso: o ultimo quadro fica, para voltar sem piscar
        ++*fechando;
        std::thread([p, n = fechando] { gst_element_set_state(p, GST_STATE_NULL); gst_object_unref(p); --*n; }).detach(); // fechar a rede nao pode parar a tela
        emit chegou();
    }
    void confere()
    {
        if (!pipe) return;
        bool caiu = g_get_monotonic_time() - visto > 6000000;
        GstBus *b = gst_element_get_bus(pipe);
        while (GstMessage *m = gst_bus_pop_filtered(b, GstMessageType(GST_MESSAGE_ERROR | GST_MESSAGE_EOS))) {
            if (GST_MESSAGE_TYPE(m) == GST_MESSAGE_ERROR) {
                GError *e = nullptr;
                gst_message_parse_error(m, &e, nullptr);
                qWarning("camera: %s", e->message);
                g_error_free(e);
            }
            caiu = true;
            gst_message_unref(m);
        }
        gst_object_unref(b);
        if (caiu) {
            const bool serviu = chegouUm;
            fecha(true);
            if (!serviu) modo = (modo + 1) % 3;
            falhas = serviu ? 0 : falhas + 1;
            // tres modos seguidos sem imagem: o servidor nao esta respondendo. Espera cada vez mais, ate 30 s
            denovo.start(falhas < 3 ? (serviu || !modo ? 1500 : 100) : qMin(30000, 1500 << qMin(falhas / 3, 5)));
        }
    }
    QString url;
    QList<Camera *> donos;
    QTimer fim, denovo, vigia;
    GstElement *pipe = nullptr;
    QMutex tranca;
    QVideoFrame novo;
    gint64 visto = 0;
    std::atomic<gint64> desde{0};
    int modo = 0, falhas = 0;
    std::shared_ptr<std::atomic<int>> fechando = std::make_shared<std::atomic<int>>(0);
    bool chegouUm = false;
};

class Camera : public QObject
{
    Q_OBJECT
    Q_PROPERTY(QString url MEMBER m_url WRITE poeUrl NOTIFY mudou)
    Q_PROPERTY(QVideoSink *saida MEMBER m_saida WRITE poeSaida NOTIFY mudou)
    Q_PROPERTY(bool vivo MEMBER m_vivo NOTIFY vivoMudou)
    Q_PROPERTY(int quadros MEMBER m_quadros)
public:
    using QObject::QObject;
    ~Camera() override { if (f) f->solta(this); }
    void poeSaida(QVideoSink *s) { m_saida = s; emit mudou(); mostra(); }
    void poeUrl(const QString &u)
    {
        if (u == m_url) return;
        if (f) { disconnect(f, nullptr, this, nullptr); f->solta(this); f = nullptr; }
        m_url = u;
        if (!u.isEmpty()) {
            f = Fonte::de(u);
            connect(f, &Fonte::chegou, this, &Camera::mostra);
            f->usa(this);
        }
        emit mudou();
        if (f) mostra(); // sem endereco = parada: o ultimo quadro continua na tela
    }
signals:
    void mudou();
    void vivoMudou();
private:
    void mostra()
    {
        const bool v = f && f->ultimo.isValid();
        if (v && m_saida) { m_saida->setVideoFrame(f->ultimo); ++m_quadros; }
        if (v != m_vivo) { m_vivo = v; emit vivoMudou(); }
    }
    QString m_url;
    QPointer<QVideoSink> m_saida;
    bool m_vivo = false;
    int m_quadros = 0;
    Fonte *f = nullptr;
};

// ---------------------------------------------------------------- teclado e mouse do PC (linhas do app do Windows, ver tela_pc.py)
class Entrada : public QObject
{
    Q_OBJECT
public:
    Entrada(QWaylandCompositor *c, QQuickWindow *w, const QString &onde) : QObject(qApp), comp(c), win(w)
    {
        raiz = w->property("raizItem").value<QQuickItem *>();
        srv.setSocketOptions(QLocalServer::UserAccessOption);
        QLocalServer::removeServer(onde);
        connect(&srv, &QLocalServer::newConnection, this, [this] {
            auto *s = srv.nextPendingConnection();
            connect(s, &QLocalSocket::readyRead, this, [this, s] {
                while (s->canReadLine()) {
                    const QByteArray r = linha(QString::fromUtf8(s->readLine()).trimmed());
                    if (!r.isEmpty()) s->write(r + "\n");
                }
            });
            connect(s, &QLocalSocket::disconnected, this, [this, s] { solta(); lado.clear(); s->deleteLater(); });
        });
        if (!srv.listen(onde)) qWarning("entrada: %s", qPrintable(srv.errorString()));
        // o segundo monitor tambem diz aos apps o tamanho dele em pixels de app (o cx_modo so cuida da caixinha)
        connect(c, &QWaylandCompositor::outputAdded, this, [this](QWaylandOutput *o) { QTimer::singleShot(0, o, [this, o] {
            auto *s = o->window();
            auto *ch = s && s != win ? s->property("chao").value<QQuickItem *>() : nullptr;
            if (!ch) return;
            auto diz = [o, ch] { const QWaylandOutputMode m((QSizeF(ch->width(), ch->height()) * o->scaleFactor()).toSize(), 60000); if (m.size().isEmpty()) return; o->addMode(m, true); o->setCurrentMode(m); };
            diz();
            connect(ch, &QQuickItem::widthChanged, o, diz);
            connect(ch, &QQuickItem::heightChanged, o, diz);
            connect(o, &QWaylandOutput::scaleFactorChanged, o, diz);
            // uma copia que some deixa a ultima imagem do app presa na linha de desenho ate esta janela acabar, e o app para esperando por ela: solta ja no quadro seguinte
            if (auto *jan = qobject_cast<QQuickWindow *>(s))
                connect(jan, &QQuickWindow::afterFrameEnd, jan, [] { if (QThread::currentThread() != qApp->thread()) QCoreApplication::sendPostedEvents(nullptr, QEvent::DeferredDelete); }, Qt::DirectConnection);
        }); });
    }
private:
    // -- segundo monitor. x e y sao sempre pontos da caixinha (raiz); o que passa da borda dela cai no outro (raiz.mons, no Main.qml)
    QQuickWindow *segunda() const { return qobject_cast<QQuickWindow *>(raiz->property("segunda").value<QObject *>()); }
    QRectF casa() const { return QRectF(0, 0, raiz->width(), raiz->height()); }
    static QRectF ret(const QVariantList &l, int i) { return QRectF(l.value(i).toDouble(), l.value(i + 1).toDouble(), l.value(i + 2).toDouble(), l.value(i + 3).toDouble()); }
    QVariantList pergunta(const char *f, const QVariantList &a) const
    {
        QVariant r;
        if (a.size() == 1) QMetaObject::invokeMethod(raiz, f, Q_RETURN_ARG(QVariant, r), Q_ARG(QVariant, a[0]));
        else QMetaObject::invokeMethod(raiz, f, Q_RETURN_ARG(QVariant, r), Q_ARG(QVariant, a[0]), Q_ARG(QVariant, a[1]), Q_ARG(QVariant, a[2]), Q_ARG(QVariant, a[3]));
        return r.toList();
    }
    QPointF cena(QQuickWindow *w) const      // o ponteiro visto de dentro desta janela
    {
        auto *ch = w == win ? nullptr : w->property("chao").value<QQuickItem *>();
        return ch ? ch->mapToScene(QPointF(x - ch->property("dx").toDouble(), y - ch->property("dy").toDouble())) : raiz->mapToScene(QPointF(x, y));
    }
    // quem recebe o mouse: com botao apertado, sempre a janela onde ele foi apertado, mesmo depois da emenda
    QQuickWindow *alvo()
    {
        QQuickWindow *s = segunda();
        if (!s) la = false;
        QQuickWindow *w = botoes && presa ? presa.data() : la ? s : win;
        if (ultima && ultima != w) { QEvent e(QEvent::Leave); QCoreApplication::sendEvent(ultima, &e); }
        ultima = w;
        return w;
    }
    QByteArray linha(const QString &l)
    {
        if (l.startsWith("t ") || l.startsWith("c ")) {
            const QString txt = QJsonDocument::fromJson("[" + l.mid(2).toUtf8() + "]").array().at(0).toString().left(200000);
            if (l[0] == 'c') copia(txt); else escreve(txt);
            return {};
        }
        const QStringList v = l.split(' ');
        const QString op = v[0];
        auto n = [&v](int i) { return i < v.size() ? v[i].toDouble() : 0.0; };
        const double W = raiz->width(), H = raiz->height();
        if (!segunda()) { tela = casa(); la = false; }
        if (op == "m") {
            const double nx = x + n(1), ny = y + n(2);
            QByteArray volta;
            if (!lado.isEmpty() && !botoes) { // arrastando nao sai pela borda
                const QRectF t = tela; // o monitor de onde ele sai; com um so, a caixinha
                const bool saiu = (lado == "direita" ? nx < t.left() : lado == "esquerda" ? nx > t.right() : lado == "cima" ? ny > t.bottom() : ny < t.top())
                    && (!segunda() || ret(pergunta("ondePonteiro", {x, y, nx, ny}), 3) == t); // ha outro monitor desse lado: passa para ele
                const bool horiz = lado == "direita" || lado == "esquerda";
                if (saiu) volta = "v " + QByteArray::number(qBound(0.0, horiz ? (ny - t.top()) / t.height() : (nx - t.left()) / t.width(), 1.0), 'f', 4);
            }
            poe(nx, ny);
            if (!volta.isEmpty()) { lado.clear(); solta(); ponteiro(false); }
            return volta;
        }
        if (op == "a") poe(n(1) * W, n(2) * H);
        else if (op == "b") botao(int(n(1)), n(2) == 1);
        else if (op == "k") tecla(int(n(1)), n(2) == 1);
        else if (op == "r") { // "r vertical horizontal"
            QQuickWindow *w = alvo();
            const QPointF p = cena(w);
            QWheelEvent e(p, p, QPoint(), QPoint(-int(n(2)), -int(n(1))), botoes, Qt::NoModifier, Qt::NoScrollPhase, false);
            e.setTimestamp(quint64(g_get_monotonic_time() / 1000)); // sem horario as listas do Qt ignoram a roda
            wl_client *c = motorChromium();
            if (c) aoPonteiro(c, WL_POINTER_AXIS_SOURCE, WL_POINTER_AXIS_SOURCE_WHEEL);
            QCoreApplication::sendEvent(w, &e);
            if (c) aoPonteiro(c, WL_POINTER_FRAME);
            ponteiro(true);
        } else if (op == "e") {
            const double f = qBound(0.0, n(2), 1.0);
            lado = v.value(1) == "fica" ? QString() : v.value(1);
            const QRectF t = segunda() ? ret(pergunta("beirada", {lado}), 0) : casa();
            if (lado == "direita") poe(t.left() + 1, t.top() + f * t.height());
            else if (lado == "esquerda") poe(t.right() - 2, t.top() + f * t.height());
            else if (lado == "cima") poe(t.left() + f * t.width(), t.bottom() - 2);
            else if (lado == "baixo") poe(t.left() + f * t.width(), t.top() + 1);
        } else if (op == "l") { // luzes do PC: Caps Lock e Num Lock iguais aqui
            if ((n(1) == 1) != caps) { tecla(58, true); tecla(58, false); }
            if ((n(2) == 1) != num) { tecla(69, true); tecla(69, false); }
        } else if (op == "s") { lado.clear(); solta(); ponteiro(false); }
        else if (op == "p") return "p";
        else if (op == "q") return "c " + QJsonDocument(QJsonArray{copiado()}).toJson(QJsonDocument::Compact).mid(1).chopped(1);
        return {};
    }
    // Chromium e apps Electron so rolam quando chega o "frame" no fim do movimento, e o QtWayland (wl_seat 4) nao manda.
    // So para eles: outro programa pode nao ter quem receba esse aviso, e ai ele fecharia.
    wl_client *motorChromium()
    {
        auto *v = comp->defaultSeat()->mouseFocus();
        if (!v || !v->surface() || !v->surface()->client()) return nullptr;
        wl_client *c = v->surface()->client()->client();
        const qint64 pid = v->surface()->client()->processId();
        if (pid != ultimoPid) {
            ultimoPid = pid;
            const QString p = QStringLiteral("/proc/%1/").arg(pid);
            const QString exe = QFile::symLinkTarget(p + "exe");
            chromium = !exe.isEmpty() && QFile::exists(p + "root" + exe.left(exe.lastIndexOf('/')) + "/chrome_100_percent.pak");
        }
        return chromium ? c : nullptr;
    }
    static void aoPonteiro(wl_client *c, int evento, int valor = -1)
    {
        int d[2] = {evento, valor};
        wl_client_for_each_resource(c, [](wl_resource *r, void *u) {
            const int *d = static_cast<int *>(u);
            if (!strcmp(wl_resource_get_class(r), "wl_pointer")) {
                if (d[1] < 0) wl_resource_post_event(r, d[0]); else wl_resource_post_event(r, d[0], uint32_t(d[1]));
            }
            return WL_ITERATOR_CONTINUE;
        }, d);
    }
    qint64 ultimoPid = 0;
    bool chromium = false;
    QString copiado() // o ultimo texto copiado em qualquer app daqui
    {
        auto *d = QWaylandCompositorPrivate::get(comp)->dataDeviceManager();
        if (!d) return {};
        for (const char *f : {"text/plain;charset=utf-8", "UTF8_STRING", "text/plain", "STRING", "TEXT"})
            if (d->m_retainedData.hasFormat(QLatin1String(f))) return QString::fromUtf8(d->m_retainedData.data(QLatin1String(f))).left(200000);
        return d->m_retainedData.text().left(200000);
    }
    void copia(const QString &t)
    {
        QMimeData d;
        d.setText(t);
        comp->overrideSelection(&d);
    }
    void escreve(const QString &t) // letra por letra; com acento ou simbolo de fora do teclado, cola
    {
        if (raiz->property("buscando").toBool()) { QMetaObject::invokeMethod(raiz, "tecla", Q_ARG(QVariant, t.simplified() == t ? t : QString(t).remove('\n'))); return; }
        if (auto *cp = campo()) { bota(cp, t.simplified() == t.trimmed() && !t.contains('\n') ? t : t.simplified()); return; }
        static const QMap<QChar, int> mapa = [] {
            QMap<QChar, int> r;
            const QString n[] = {"1234567890-=", "qwertyuiop", QStringLiteral("asdfghjkl\u00e7"), "'", "zxcvbnm,.;", "/", "[", "]"};
            const QString s[] = {QStringLiteral("!@#$%\u0001&*()_+"), "QWERTYUIOP", QStringLiteral("ASDFGHJKL\u00c7"), "\"", "ZXCVBNM<>:", "?", "{", "}"};
            const int i[] = {2, 16, 30, 41, 44, 89, 27, 43};
            for (int k = 0; k < 8; ++k) for (int j = 0; j < n[k].size(); ++j) { r[n[k][j]] = i[k] + j; r[s[k][j]] = 1000 + i[k] + j; }
            r[' '] = 57; r['\n'] = 28; r['\t'] = 15;
            return r;
        }();
        bool da = t.size() < 400;
        for (QChar c : t) da = da && mapa.contains(c);
        if (!da) { copia(t); tecla(29, true); tecla(47, true); tecla(47, false); tecla(29, false); return; }
        for (QChar c : t) {
            const int k = mapa[c];
            if (k > 1000) tecla(42, true);
            tecla(k % 1000, true); tecla(k % 1000, false);
            if (k > 1000) tecla(42, false);
        }
    }
    void ponteiro(bool v)
    {
        auto *s = segunda();
        if (auto *p = win->property("ponteiroItem").value<QQuickItem *>()) {
            p->setPosition(QPointF(x, y));
            QMetaObject::invokeMethod(p, "mexeu", Q_ARG(QVariant, v && !(s && la)));
        }
        if (!s) return;
        if (auto *p = s->property("ponteiroItem").value<QQuickItem *>()) {
            p->setPosition(QPointF(x - tela.left(), y - tela.top()));
            QMetaObject::invokeMethod(p, "mexeu", Q_ARG(QVariant, v && la));
        }
    }
    void mouse(QEvent::Type t, Qt::MouseButton b)
    {
        QQuickWindow *w = alvo();
        const QPointF p = cena(w);
        QMouseEvent e(t, p, p, p, b, botoes, Qt::NoModifier);
        QCoreApplication::sendEvent(w, &e);
        ponteiro(true);
    }
    void poe(double nx, double ny)
    {
        if (segunda()) {
            const QVariantList r = pergunta("ondePonteiro", {x, y, nx, ny});
            if (r.size() == 7) { x = r[0].toDouble(); y = r[1].toDouble(); la = r[2].toBool(); tela = ret(r, 3); }
        } else {
            la = false;
            tela = casa();
            x = qBound(0.0, nx, raiz->width() - 1);
            y = qBound(0.0, ny, raiz->height() - 1);
        }
        mouse(QEvent::MouseMove, Qt::NoButton);
    }
    void botao(int c, bool on)
    {
        static const QMap<int, Qt::MouseButton> m = {{0x110, Qt::LeftButton}, {0x111, Qt::RightButton}, {0x112, Qt::MiddleButton}, {0x113, Qt::BackButton}, {0x114, Qt::ForwardButton}};
        const auto b = m.value(c, Qt::NoButton);
        if (b == Qt::NoButton || (!on && !(botoes & b))) return;
        if (on && (botoes & b)) botao(c, false); // o "soltar" anterior se perdeu no caminho: sem isto o clique novo tambem se perdia
        if (on && !botoes) presa = alvo();
        botoes.setFlag(b, on);
        if (!on && !botoes && presa) { // o soltar vai para quem recebeu o apertar; so depois o mouse passa a valer onde esta
            QQuickWindow *w = presa;
            const QPointF p = cena(w);
            QMouseEvent e(QEvent::MouseButtonRelease, p, p, p, b, botoes, Qt::NoModifier);
            QCoreApplication::sendEvent(w, &e);
            presa = nullptr;
            if (alvo() != w) mouse(QEvent::MouseMove, Qt::NoButton); else ponteiro(true);
            return;
        }
        mouse(on ? QEvent::MouseButtonPress : QEvent::MouseButtonRelease, b);
        if (!on) return;
        // o Qt so percebe os dois cliques no mouse ligado aqui; este chega pela rede, entao a conta e nossa, com o tempo e a folga dele
        const auto *h = QGuiApplication::styleHints();
        const qint64 t = g_get_monotonic_time() / 1000;
        const bool dois = b == ultimoB && ultimaJ == presa && t - ultimoT < h->mouseDoubleClickInterval() && (QPointF(x, y) - ultimoP).manhattanLength() < h->mouseDoubleClickDistance() * 2;
        ultimoB = dois ? Qt::NoButton : b; ultimoT = t; ultimoP = QPointF(x, y); ultimaJ = presa; // o terceiro clique comeca outra conta
        if (dois) mouse(QEvent::MouseButtonDblClick, b);
    }
    void tecla(int c, bool on)
    {
        if (c <= 0 || c >= 768) return;
        cxUsou();
        const bool ja = teclas.contains(c);
        if (on == ja) { if (on) cxAtalho(c, true, true); return; }   // o PC repete a tecla segurada: so interessa para o volume
        if (on) teclas.append(c); else teclas.removeAll(c);
        if (cxAtalho(c, on, false)) return;
        if (on && c == 58) caps = !caps;
        if (on && c == 69) num = !num;
        auto *k = QWaylandKeyboardPrivate::get(comp->defaultSeat()->keyboard());
        const bool busca = raiz->property("buscando").toBool() || raiz->property("gaveta").toBool(); // gaveta aberta: o texto e da busca dela, nao do app embaixo
        QQuickItem *cp = busca ? nullptr : campo();
        if (busca || cp) {
            const QString t = on ? letra(k, c) : QString();
            k->updateModifierState(c + 8, on);
            if (on && cp) noCampo(cp, c, t);
            else if (on && c == 14) QMetaObject::invokeMethod(raiz, "especial", Q_ARG(QVariant, int(Qt::Key_Backspace)));
            else if (on && (c == 28 || c == 96 || c == 1)) QMetaObject::invokeMethod(raiz, "especial", Q_ARG(QVariant, int(Qt::Key_Return)));
            else if (!t.isEmpty()) QMetaObject::invokeMethod(raiz, "tecla", Q_ARG(QVariant, t));
            return;
        }
        k->sendKeyEvent(c + 8, on);
        k->updateModifierState(c + 8, on); // Shift, Ctrl, Alt, AltGr e Caps Lock valem para a proxima tecla
    }
    QQuickItem *campo() const // caixa de texto da propria caixinha (Campo.qml) esperando texto
    {
        // a do segundo monitor vem antes: o Qt so da foco a janela principal, entao quem diz que esta em uso e o Campo.qml
        if (auto *c = raiz->property("campoLa").value<QQuickItem *>(); c && c->isVisible()) return c;
        auto *f = win->activeFocusItem();
        if (f && f->inherits("QQuickTextInput")) return f;
        return nullptr;
    }
    QString letra(QWaylandKeyboardPrivate *k, int c) // o que essa tecla escreve, com Shift, AltGr e acento
    {
        if (!k->xkbState()) return {};
        if (!acentos) {
            if (auto *x = xkb_context_new(XKB_CONTEXT_NO_FLAGS)) {
                if (auto *t = xkb_compose_table_new_from_locale(x, "en_US.UTF-8", XKB_COMPOSE_COMPILE_NO_FLAGS)) acentos = xkb_compose_state_new(t, XKB_COMPOSE_STATE_NO_FLAGS);
                xkb_context_unref(x);
            }
        }
        char b[16] = {};
        if (acentos && xkb_compose_state_feed(acentos, xkb_state_key_get_one_sym(k->xkbState(), c + 8)) == XKB_COMPOSE_FEED_ACCEPTED) {
            const auto e = xkb_compose_state_get_status(acentos);
            if (e == XKB_COMPOSE_COMPOSING) return {};
            if (e == XKB_COMPOSE_COMPOSED) xkb_compose_state_get_utf8(acentos, b, sizeof b);
            if (e != XKB_COMPOSE_NOTHING) xkb_compose_state_reset(acentos);
            if (e == XKB_COMPOSE_COMPOSED) return QString::fromUtf8(b);
        }
        xkb_state_key_get_utf8(k->xkbState(), c + 8, b, sizeof b);
        const QString t = QString::fromUtf8(b);
        return t.isEmpty() || t[0] < QChar(' ') || t[0] == QChar(127) ? QString() : t;
    }
    void noCampo(QQuickItem *cp, int c, const QString &t)
    {
        static const QMap<int, int> esp = {{14, Qt::Key_Backspace}, {28, Qt::Key_Return}, {96, Qt::Key_Enter}, {102, Qt::Key_Home}, {107, Qt::Key_End}, {105, Qt::Key_Left}, {106, Qt::Key_Right}, {111, Qt::Key_Delete}};
        static const QMap<int, int> comCtrl = {{30, Qt::Key_A}, {45, Qt::Key_X}, {46, Qt::Key_C}, {44, Qt::Key_Z}};
        const bool ctrl = teclas.contains(29) || teclas.contains(97), sh = teclas.contains(42) || teclas.contains(54);
        Qt::KeyboardModifiers m = sh ? Qt::ShiftModifier : Qt::NoModifier;
        if (ctrl) m |= Qt::ControlModifier;
        if (ctrl && c == 47) { bota(cp, copiado().simplified()); return; }
        if (c == 1) { cp->setFocus(false); raiz->setProperty("teclado", false); raiz->setProperty("campoLa", QVariant::fromValue<QQuickItem *>(nullptr)); return; }
        const int q = esp.contains(c) ? esp[c] : ctrl ? comCtrl.value(c) : 0;
        if (q) { QKeyEvent e(QEvent::KeyPress, q, m); QCoreApplication::sendEvent(cp, &e); if (ctrl && (c == 45 || c == 46)) copia(QGuiApplication::clipboard()->text()); }
        else if (!t.isEmpty() && (!ctrl || teclas.contains(100))) bota(cp, t);
    }
    void bota(QQuickItem *cp, const QString &t)
    {
        if (t.isEmpty()) return;
        QKeyEvent e(QEvent::KeyPress, 0, Qt::NoModifier, t);
        QCoreApplication::sendEvent(cp, &e);
    }
    xkb_compose_state *acentos = nullptr;
    void solta()
    {
        for (int c : QList<int>(teclas)) tecla(c, false);
        for (int b : {0x110, 0x111, 0x112, 0x113, 0x114}) botao(b, false);
    }
    QWaylandCompositor *comp;
    QQuickWindow *win;
    QQuickItem *raiz;
    QLocalServer srv;
    QString lado;
    double x = 360, y = 640;
    bool la = false;                       // o ponteiro esta no segundo monitor
    QRectF tela;                           // o monitor onde ele esta, em pontos da caixinha
    Qt::MouseButton ultimoB = Qt::NoButton; // o clique anterior, para os dois cliques
    qint64 ultimoT = 0;
    QPointF ultimoP;
    QPointer<QQuickWindow> ultimaJ;
    QPointer<QQuickWindow> presa, ultima;  // onde o botao foi apertado; quem recebeu o ultimo movimento
    Qt::MouseButtons botoes;
    QList<int> teclas;
    bool caps = false, num = false;
};

// ---------------------------------------------------------------- app que troca o tamanho da imagem sem mudar o da janela
// O QtWayland so refaz o recorte da imagem quando o item muda de tamanho; sem isto ela fica esticada (Chromium ao redesenhar).
// Mudando de tamanho sem parar, o app joga fora o desenho de agora antes de entregar o proximo, e o Qt pintava o vazio: um quadro preto.
// O ultimo fica na tela ate o proximo chegar. Um por item, ligado depois do Qt: ele precisa ver primeiro se ja ha desenho novo
static void seguraDesenho(QWaylandSurface *s)
{
    for (QWaylandView *v : s->views()) {
        if (v->property("cxPreso").toBool()) { v->setProperty("cxPreso", false); v->setBufferLocked(false); }
        auto *i = qobject_cast<QWaylandQuickItem *>(v->renderObject());
        QQuickWindow *w = i ? i->window() : nullptr;
        if (!w || i->property("cxJanela").value<QObject *>() == w) continue;
        i->setProperty("cxJanela", QVariant::fromValue<QObject *>(w));
        QObject::connect(w, &QQuickWindow::beforeSynchronizing, i, [i, w] {
            QWaylandView *v = i->view();
            QWaylandSurface *s = i->surface();
            if (i->window() != w || !v || !s || v->isBufferLocked() || !s->hasContent() || v->currentBuffer().hasContent()) return;
            v->setProperty("cxPreso", true);
            v->setBufferLocked(true);
        }, Qt::DirectConnection);
    }
}
// O Chromium joga fora o desenho logo depois de entregar e so manda outro quando a tela avisa que ja mostrou. Sem desenho o Qt nunca avisa:
// um esperava pelo outro para sempre, com a janela vazia. Aqui o aviso sai assim mesmo. Para sozinho em 2 s; cada entrega do app recomeca a conta
static void destrava(QWaylandSurface *s)
{
    auto *t = new QTimer(s);
    t->setInterval(50);
    QObject::connect(s, &QWaylandSurface::redraw, t, [t] { t->setProperty("vez", 0); t->start(); });
    QObject::connect(t, &QTimer::timeout, s, [s, t] {
        const int vez = t->property("vez").toInt() + 1;
        if (s->hasContent() || vez > 40) return t->stop();
        t->setProperty("vez", vez);
        s->frameStarted();
        s->sendFrameCallbacks();
    });
}
static void vigiaRecorte(QWaylandCompositor *c)
{
    QObject::connect(c, &QWaylandCompositor::surfaceCreated, c, [](QWaylandSurface *s) {
        QObject::connect(s, &QWaylandSurface::redraw, s, [s] { seguraDesenho(s); });
        destrava(s);
        auto refaz = [s] {
            for (QWaylandView *v : s->views())
                if (auto *i = qobject_cast<QWaylandQuickItem *>(v->renderObject())) {
                    // camada dentro do app (lista da barra de endereco do Chromium): nasce pequena, cresce, e o Qt nao acompanha
                    if (qobject_cast<QWaylandQuickItem *>(i->parentItem()) && v->output() && !s->destinationSize().isEmpty())
                        i->setSize(QSizeF(s->destinationSize()) * v->output()->scaleFactor());
                    const double h = qRound(i->height());
                    if (h > 0) i->setHeight(i->height() == h ? h + .02 : h);
                }
        };
        QObject::connect(s, &QWaylandSurface::bufferSizeChanged, s, refaz);
        QObject::connect(s, &QWaylandSurface::sourceGeometryChanged, s, refaz);
        QObject::connect(s, &QWaylandSurface::destinationSizeChanged, s, refaz);
    });
}

// ---------------------------------------------------------------- a tela para o PC: quadros crus 1280x720 num soquete (tela_pc.py codifica)
class Tela
{
    static constexpr int L = 1280, A = 720;
    std::mutex m;
    std::condition_variable cv;
    std::vector<char> quadro = std::vector<char>(L * A * 4);
    unsigned long n = 0;
    int vendo = 0;
    qint64 em = 0;
    GLuint fbo = 0, tex = 0;
    QQuickWindow *win;
    void atende(int s)
    {
        { std::lock_guard<std::mutex> g(m); ++vendo; }
        QMetaObject::invokeMethod(win, "update", Qt::QueuedConnection);
        unsigned long visto = 0;
        int parado = 0;
        std::vector<char> q(quadro.size());
        for (;;) {
            {
                std::unique_lock<std::mutex> g(m);
                const bool tem = cv.wait_for(g, std::chrono::milliseconds(200), [&] { return n != visto; });
                parado = tem ? 0 : parado + 1;
                if (!tem && parado > 2 && parado % 5) { // tela parada: repete um por segundo
                    g.unlock();
                    char c;
                    if (recv(s, &c, 1, MSG_DONTWAIT | MSG_PEEK) == 0) break;
                    continue;
                }
                if (!n) continue;
                visto = n;
                q = quadro;
            }
            size_t foi = 0;
            while (foi < q.size()) {
                const ssize_t r = send(s, q.data() + foi, q.size() - foi, MSG_NOSIGNAL);
                if (r <= 0) break;
                foi += r;
            }
            if (foi < q.size()) break;
        }
        close(s);
        std::lock_guard<std::mutex> g(m);
        --vendo;
    }
public:
    Tela(QQuickWindow *w, const QByteArray &onde) : win(w)
    {
        QObject::connect(w, &QQuickWindow::afterRendering, w, [this] { captura(); }, Qt::DirectConnection);
        std::thread([this, onde] {
            const int s = socket(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0);
            sockaddr_un a = {};
            a.sun_family = AF_UNIX;
            strncpy(a.sun_path, onde.constData(), sizeof(a.sun_path) - 1);
            unlink(a.sun_path);
            if (bind(s, reinterpret_cast<sockaddr *>(&a), sizeof a) || chmod(a.sun_path, 0600) || listen(s, 4)) { qWarning("tela: soquete falhou"); return; }
            for (;;) {
                const int c = accept4(s, nullptr, nullptr, SOCK_CLOEXEC);
                if (c >= 0) std::thread([this, c] { atende(c); }).detach();
            }
        }).detach();
    }
    void captura()
    {
        { std::lock_guard<std::mutex> g(m); if (!vendo) return; }
        const qint64 t = g_get_monotonic_time();
        if (t - em < 30000) { QMetaObject::invokeMethod(win, "update", Qt::QueuedConnection); return; } // 30 por segundo; o ultimo quadro nunca se perde
        em = t;
        win->beginExternalCommands();
        auto *f = QOpenGLContext::currentContext()->extraFunctions();
        GLint antes = 0;
        f->glGetIntegerv(GL_FRAMEBUFFER_BINDING, &antes);
        if (!fbo) {
            f->glGenTextures(1, &tex);
            f->glBindTexture(GL_TEXTURE_2D, tex);
            f->glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, L, A, 0, GL_RGBA, GL_UNSIGNED_BYTE, nullptr);
            f->glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR);
            f->glGenFramebuffers(1, &fbo);
            f->glBindFramebuffer(GL_FRAMEBUFFER, fbo);
            f->glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, tex, 0);
        }
        const QSize s = win->size() * win->effectiveDevicePixelRatio();
        f->glBindFramebuffer(GL_READ_FRAMEBUFFER, antes);
        f->glBindFramebuffer(GL_DRAW_FRAMEBUFFER, fbo);
        f->glBlitFramebuffer(0, 0, s.width(), s.height(), 0, A, L, 0, GL_COLOR_BUFFER_BIT, GL_LINEAR); // de cabeca para cima
        f->glBindFramebuffer(GL_READ_FRAMEBUFFER, fbo);
        {
            std::lock_guard<std::mutex> g(m);
            f->glPixelStorei(GL_PACK_ALIGNMENT, 4);
            f->glReadPixels(0, 0, L, A, GL_RGBA, GL_UNSIGNED_BYTE, quadro.data());
            ++n;
        }
        f->glBindFramebuffer(GL_FRAMEBUFFER, antes);
        win->endExternalCommands();
        cv.notify_all();
    }
};

extern "C" void cx_registra()
{
    gst_init(nullptr, nullptr);
    // as imagens da rede (Qt) e as cameras (GStreamer) pedem estes dois em ordens contrarias; juntas, na partida, uma esperava a outra
    // para sempre: sem camera e sem capas ate reiniciar. Prontos desde ja, ninguem espera ninguem
    g_network_monitor_get_default();
    g_proxy_resolver_get_default();
    std::thread([] {
        if (GstElement *d = gst_element_factory_make("nvh264dec", nullptr)) {
            gst_element_set_state(d, GST_STATE_READY);
            gst_element_set_state(d, GST_STATE_NULL);
            gst_object_unref(d);
        }
        placaPronta = true;
    }).detach();
    qmlRegisterType<Camera>("Caixinha", 1, 0, "Camera");
}
extern "C" int cx_pc(QObject *o, const char *pasta)
{
    auto *c = qobject_cast<QWaylandCompositor *>(o);
    QQuickWindow *w = nullptr;
    for (QWindow *j : QGuiApplication::topLevelWindows()) if ((w = qobject_cast<QQuickWindow *>(j))) break;
    if (!c || !w || !w->property("raizItem").value<QQuickItem *>()) return 0;
    c->setRetainedSelectionEnabled(true); // o copiado continua valendo depois que o app fecha
    vigiaRecorte(c);
    cxAtalhosDe(w->property("raizItem").value<QQuickItem *>());
    cxPassaDe(w->property("raizItem").value<QQuickItem *>());
    new Entrada(c, w, QString::fromUtf8(pasta) + "/entrada2.sock");
    new Tela(w, QByteArray(pasta) + "/tela2.sock");
    return 1;
}
#include "nativo.moc"
