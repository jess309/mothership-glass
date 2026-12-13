// SPDX-License-Identifier: GPL-3.0-only
// Launch a full browser in app mode, with one profile and window class per service.
#include <KWindowInfo>
#include <KX11Extras>
#include <QApplication>
#include <QDir>
#include <QFile>
#include <QMessageBox>
#include <QStandardPaths>
#include <algorithm>
#include <unistd.h>

struct Service {
    QString key, name, url;
};

static const Service services[] = {
    {"notes", "Apple Notes", "https://www.icloud.com/notes/"},
    {"photos", "iCloud Photos", "https://www.icloud.com/photos/"},
    {"music", "Apple Music", "https://music.apple.com/"},
};

static QStringList browser()
{
    using Paths = QStandardPaths;
    for (const auto *program : {"chromium", "chromium-browser", "google-chrome-stable", "google-chrome"}) {
        const auto exe = Paths::findExecutable(program);
        if (!exe.isEmpty())
            return {exe};
    }
    const auto flatpak = Paths::findExecutable("flatpak");
    if (!flatpak.isEmpty()) {
        for (const QString &id : {QStringLiteral("org.chromium.Chromium"), QStringLiteral("com.google.Chrome")}) {
            if (!Paths::locate(Paths::ApplicationsLocation, id + ".desktop").isEmpty())
                return {flatpak, "run", id};
        }
    }
    return {};
}

static bool prepareProfile(const QString &path)
{
    if (QFileInfo::exists(path))
        return QFileInfo(path).isDir() && !QFileInfo(path).isSymLink();

    // Seed only a new profile. Never inspect, overwrite or import browser state.
    if (!QDir::isAbsolutePath(path) || !QDir().mkpath(path) ||
        !QFile::setPermissions(path, QFile::ReadOwner | QFile::WriteOwner | QFile::ExeOwner) ||
        !QDir().mkpath(path + "/Default"))
        return false;
    QFile prefs(path + "/Default/Preferences");
    const QByteArray initial = R"({"browser":{"custom_chrome_frame":false}})";
    return prefs.open(QIODevice::WriteOnly | QIODevice::NewOnly) &&
           prefs.write(initial) == initial.size() && prefs.flush();
}

static bool activateExisting(const QString &id)
{
    for (const auto window : KX11Extras::windows()) {
        const KWindowInfo info(window, NET::Properties(), NET::WM2WindowClass);
        if (info.valid() && info.windowClassClass() == id.toLatin1()) {
            KX11Extras::activateWindow(window);
            QGuiApplication::sync();
            return true;
        }
    }
    return false;
}

int main(int argc, char **argv)
{
    if (argc != 2)
        return 2;
    const auto service = std::find_if(std::begin(services), std::end(services),
        [key = QString::fromLatin1(argv[1])](const Service &s) { return s.key == key; });
    if (service == std::end(services))
        return 2;

    // Chromium Flatpak on native Wayland uses the browser's app ID for
    // every --app window. XWayland honors --class and KDE's StartupWMClass.
    const bool haveDisplay = !qEnvironmentVariableIsEmpty("DISPLAY");
    char platform[] = "-platform", xcb[] = "xcb";
    char *qtArgs[] = {argv[0], platform, xcb, nullptr};
    int qtArgc = haveDisplay ? 3 : 1;
    QApplication app(qtArgc, qtArgs);
    const auto id = "local.mothership." + service->key;
    app.setDesktopFileName(id);
    app.setApplicationDisplayName(service->name);
    auto error = [&](const QString &message) {
        QMessageBox::warning(nullptr, service->name, message);
        return 1;
    };
    if (!haveDisplay)
        return error("Enable XWayland in Plasma to give this app its own dock icon.");
    if (activateExisting(id))
        return 0;

    auto command = browser();
    if (command.isEmpty())
        return error("Install Chromium or Google Chrome, either locally or with Flatpak.");
    const auto data = QStandardPaths::writableLocation(QStandardPaths::GenericDataLocation);
    const auto profile = data + "/Mothership/" + service->key + "/browser";
    if (data.isEmpty() || !prepareProfile(profile))
        return error("Could not create the private application profile.");

    command << "--user-data-dir=" + profile << "--ozone-platform=x11"
            << "--no-first-run" << "--no-default-browser-check"
            << "--class=" + id << "--app=" + service->url;
    // Replace the launcher so the app stays in the same Plasma launch job.
    QList<QByteArray> bytes;
    for (const auto &arg : command)
        bytes.append(QFile::encodeName(arg));
    QList<char *> args;
    for (auto &arg : bytes)
        args.append(arg.data());
    args.append(nullptr);
    execv(args.first(), args.data());
    return error("Could not start the application browser.");
}
