// SPDX-License-Identifier: GPL-2.0-or-later
#include <QCoreApplication>
#include <QQuickItem>
#include <QQmlExtensionPlugin>
#include <QQmlContext>
#include <QQmlEngine>
#include <QTimer>
#include <QSet>
#include <effect/effecthandler.h>
#include <effect/quickeffect.h>

// The KWin script API can reorder desktops, but cannot locate the built-in
// Overview's scene. Only observe effect/screen changes, never global input.
class OverviewBridge : public QObject
{
    Q_OBJECT
public:
    OverviewBridge() {
        QTimer::singleShot(0, this, &OverviewBridge::start);
    }

    Q_INVOKABLE void attachOffset(QQuickItem *item, QObject *offset) {
        if (auto *t = qobject_cast<QQuickTransform *>(offset); item && t)
            t->appendToItem(item);
    }

Q_SIGNALS:
    void foundStrip(QQuickItem *scene, QQuickItem *bar, QQuickItem *repeater);

private:
    QSet<QQuickItem *> bound;
    int attempts = 0;
    void start() {
        if (!QCoreApplication::applicationVersion().startsWith("6.8."))
            return;
        using namespace KWin;
        if (!effects) {
            if (++attempts < 40)
                QTimer::singleShot(250, this, &OverviewBridge::start);
            return;
        }
        connect(effects, &EffectsHandler::activeFullScreenEffectChanged,
                this, &OverviewBridge::scan, Qt::QueuedConnection);
        connect(effects, &EffectsHandler::screenAdded,
                this, &OverviewBridge::scan, Qt::QueuedConnection);
        connect(effects, &EffectsHandler::screenRemoved,
                this, &OverviewBridge::scan, Qt::QueuedConnection);
        qInfo() << "Mothership Overview Reorder: ready";
        scan();
    }
    void scan() {
        using namespace KWin;
        if (!effects)
            return;
        auto *effect = qobject_cast<QuickSceneEffect *>(effects->findEffect(QStringLiteral("overview")));
        if (!effect || !effect->inherits("KWin::OverviewEffect"))
            return;
        connect(effect, &QuickSceneEffect::activated, this, &OverviewBridge::scan,
                Qt::ConnectionType(Qt::QueuedConnection | Qt::UniqueConnection));
        if (!effect->isRunning())
            return;
        for (auto *screen : effects->screens()) {
            auto *view = effect->viewForScreen(screen);
            auto *scene = view ? view->rootItem() : nullptr;
            auto *context = scene ? qmlContext(scene) : nullptr;
            if (!context || bound.contains(scene) || qmlEngine(scene) != qmlEngine(this))
                continue;
            auto *bar = qobject_cast<QQuickItem *>(context->objectForName("bar"));
            auto *repeater = qobject_cast<QQuickItem *>(context->findObjectRecursively("desktopRepeater"));
            if (!bar || !repeater || !bar->isAncestorOf(repeater) || !scene->isAncestorOf(bar))
                continue;
            // Overview caches views. Keep exactly one controller per live scene.
            bound.insert(scene);
            connect(scene, &QObject::destroyed, this, [this, scene] { bound.remove(scene); });
            Q_EMIT foundStrip(scene, bar, repeater);
        }
    }
};

class BridgePlugin : public QQmlExtensionPlugin
{
    Q_OBJECT
    Q_PLUGIN_METADATA(IID QQmlExtensionInterface_iid)
public:
    void registerTypes(const char *uri) override {
        qmlRegisterType<OverviewBridge>(uri, 1, 0, "OverviewBridge");
    }
};
#include "bridge.moc"
