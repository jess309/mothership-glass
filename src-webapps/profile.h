// SPDX-License-Identifier: GPL-3.0-only
#pragma once
#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <unistd.h>

inline bool prepareProfile(const QString &path)
{
    const QFileInfo profile(path);
    if (!profile.isAbsolute() || profile.isSymLink())
        return false;
    if (profile.exists()) {
        // An existing profile must be private too. Never open its browser data.
        const auto shared = QFile::ReadGroup | QFile::WriteGroup | QFile::ExeGroup |
                            QFile::ReadOther | QFile::WriteOther | QFile::ExeOther;
        return profile.isDir() && profile.ownerId() == geteuid() && !(profile.permissions() & shared);
    }

    // Create the private directory with its final permissions before seeding it.
    const auto owner = QFile::ReadOwner | QFile::WriteOwner | QFile::ExeOwner;
    if (!QDir().mkpath(profile.absolutePath()) || !QDir().mkdir(path, owner) ||
        !QDir(path).mkdir("Default"))
        return false;
    QFile prefs(path + "/Default/Preferences");
    const QByteArray initial = R"({"browser":{"custom_chrome_frame":false}})";
    return prefs.open(QIODevice::WriteOnly | QIODevice::NewOnly) &&
           prefs.write(initial) == initial.size() && prefs.flush();
}
