// SPDX-License-Identifier: GPL-3.0-only
import QtQuick
import org.kde.plasma.workspace.dbus as DBus

DBus.SignalWatcher {
    service: "org.kde.plasmashell"
    path: "/PlasmaShell"
    iface: "org.kde.PlasmaShell"
    signal changed(int screen)
    function dbuswallpaperChanged(screen) { changed(Number(screen)) }
}
