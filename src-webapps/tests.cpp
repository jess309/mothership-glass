// SPDX-License-Identifier: GPL-3.0-only
#include "profile.h"
#include <QTemporaryDir>
#include <QDebug>

#define VERIFY(check) do { if (!(check)) { qCritical() << "Profile check failed:" << #check; return 1; } } while (0)

int main()
{
    QTemporaryDir temp;
    VERIFY(temp.isValid());
    const auto path = temp.filePath("App Data/notes/browser");
    VERIFY(prepareProfile(path));
    VERIFY(!prepareProfile(QDir::current().relativeFilePath(path)));
    const auto alias = temp.filePath("alias");
    VERIFY(QFile::link(path, alias) && !prepareProfile(alias));
    QFile prefs(path + "/Default/Preferences");
    VERIFY(prefs.open(QIODevice::ReadWrite));
    VERIFY(prefs.readAll().contains("\"custom_chrome_frame\":false"));
    VERIFY(prefs.resize(0) && prefs.write("{}") == 2);
    prefs.close();
    VERIFY(prepareProfile(path));
    VERIFY(prefs.open(QIODevice::ReadOnly) && prefs.readAll() == "{}");
    VERIFY(QFile::setPermissions(path, QFile::permissions(path) | QFile::ReadOther));
    VERIFY(!prepareProfile(path));
    qInfo() << "PASS: private profiles, path validation and preservation of existing preferences";
}
