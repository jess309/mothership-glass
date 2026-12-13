// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick

Loader {
    // Keep a future, incompatible compositor from loading the native helper.
    active: Qt.application.version.startsWith("6.8.")
    source: "Reorder.qml"
}
