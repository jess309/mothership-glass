// SPDX-License-Identifier: GPL-3.0-only
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import QtQml.Models
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid

PlasmoidItem {
    id: root
    Plasmoid.status: PlasmaCore.Types.HiddenStatus
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    Layout.minimumWidth: 0
    Layout.preferredWidth: 0
    Layout.maximumWidth: 0
    preferredRepresentation: fullRepresentation
    fullRepresentation: Item { implicitWidth: 0; implicitHeight: 0 }
    activationTogglesExpanded: false

    // The tray owns both the history and the popup, even in a collapsed slot.
    readonly property var tray: Array.from(Plasmoid.containment?.applets ?? []).find(
        applet => applet.pluginName === "org.kde.plasma.systemtray") ?? null
    component Entry: QtObject {
        required property var model
        readonly property var history: model.itemType === "Plasmoid"
                && model.itemId === "org.kde.plasma.notifications" && model.hasApplet
                ? model.applet : null
    }
    Instantiator {
        id: entries
        model: root.tray?.systemTrayModel ?? null
        delegate: Entry {}
    }
    property bool confirmed: false
    Plasmoid.onActivated: {
        for (let i = 0; i < entries.count; ++i) {
            const target = (entries.objectAt(i) as Entry)?.history
            if (target) {
                target.expanded = !target.expanded
                if (!root.confirmed && target.expanded) {
                    root.confirmed = true
                    console.info("Mothership connected to the Plasma notification popup")
                }
                return
            }
        }
        console.warn("Mothership notification gesture requires the Notifications tray widget")
    }
}
