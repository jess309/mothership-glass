// SPDX-License-Identifier: GPL-3.0-only
// Loaded only by the opt-in KDE file chooser backend. No global key binding.
#include <KDirOperator>
#include <KFileItem>
#include <KFileWidget>
#include <QAbstractItemView>
#include <QApplication>
#include <QFileInfo>
#include <QGenericPlugin>
#include <QKeyEvent>
#include <QPointer>
#include <QProcess>
#include <QStandardPaths>
#include <QTimer>

class FileListPreview final : public QObject {
    QPointer<QAbstractItemView> list;
    QPointer<KFileWidget> picker;
    QString viewer;

    void watch(QWidget *target) {
        if (list) list->removeEventFilter(this);
        list = nullptr;
        picker = nullptr;
        auto *view = qobject_cast<QAbstractItemView *>(target);
        if (!view) return;
        for (auto *p = view->parentWidget(); p; p = p->parentWidget()) {
            auto *file = qobject_cast<KFileWidget *>(p);
            if (!file) continue;
            if (file->dirOperator() && file->dirOperator()->view() == view) {
                picker = file;
                list = view;
                view->installEventFilter(this);
            }
            break;
        }
    }

    bool eventFilter(QObject *obj, QEvent *event) override {
        if (obj != list || !picker || QApplication::focusWidget() != list ||
            (event->type() != QEvent::ShortcutOverride && event->type() != QEvent::KeyPress))
            return false;
        auto *key = static_cast<QKeyEvent *>(event);
        if (key->key() != Qt::Key_Space || key->modifiers() != Qt::NoModifier ||
            picker->operationMode() != KFileWidget::Opening || !picker->dirOperator() ||
            list != picker->dirOperator()->view()) return false;
        QStringList paths;
        const auto selected = picker->dirOperator()->selectedItems();
        for (const auto &item : selected) {
            const QUrl url = item.url();
            if (!url.isLocalFile() || !url.host().isEmpty()) return false;
            const QFileInfo info(url.toLocalFile());
            if (!info.isAbsolute() || !info.isFile()) return false;
            paths << info.absoluteFilePath();
        }
        if (paths.isEmpty()) return false;
        if (event->type() == QEvent::ShortcutOverride || key->isAutoRepeat()) {
            event->accept();
            return true;
        }
        // Pass local paths as separate arguments. Never accept the dialog,
        // change its selection or pass the portal plugin to the preview process.
        QProcess preview;
        auto env = QProcessEnvironment::systemEnvironment();
        env.remove("QT_QPA_GENERIC_PLUGINS");
        env.remove("QT_PLUGIN_PATH");
        preview.setProcessEnvironment(env);
        preview.setProgram(viewer);
        preview.setArguments(paths);
        return preview.startDetached();
    }

public:
    FileListPreview() {
        // QApplication may still be in its base constructor at plugin load.
        QTimer::singleShot(0, this, [this] {
            if (!qobject_cast<QApplication *>(QCoreApplication::instance())) return;
            viewer = QStringLiteral("/usr/bin/mothership-quicklook");
            if (!QFileInfo(viewer).isExecutable()) {
                viewer = QStandardPaths::writableLocation(QStandardPaths::GenericDataLocation)
                        + QStringLiteral("/dolphin/quicklook/quicklook");
                if (!QFileInfo(viewer).isExecutable()) return;
            }
            connect(qApp, &QApplication::focusChanged, this,
                    [this](QWidget *, QWidget *now) { watch(now); });
            watch(QApplication::focusWidget());
        });
    }
};

class MothershipPickerPlugin final : public QGenericPlugin {
    Q_OBJECT
    Q_PLUGIN_METADATA(IID QGenericPluginFactoryInterface_iid FILE "portal.json")
public:
    QObject *create(const QString &name, const QString &) override {
        if (name.compare(QStringLiteral("mothershippreview"), Qt::CaseInsensitive) != 0 ||
            QFileInfo(QCoreApplication::applicationFilePath()).fileName() != QStringLiteral("xdg-desktop-portal-kde"))
            return nullptr;
        return new FileListPreview;
    }
};

#include "portal.moc"
