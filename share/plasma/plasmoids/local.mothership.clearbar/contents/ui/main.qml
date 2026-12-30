// SPDX-License-Identifier: GPL-3.0-only
import QtQuick
import QtQuick.Layouts
import org.kde.ksvg as KSvg
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid

PlasmoidItem {
    id: root

    // No panel space or mouse input. The menu and tray keep their own popups.
    Plasmoid.status: PlasmaCore.Types.HiddenStatus
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    Layout.minimumWidth: 0
    Layout.preferredWidth: 0
    Layout.maximumWidth: 0
    preferredRepresentation: fullRepresentation
    fullRepresentation: Item { implicitWidth: 0; implicitHeight: 0 }

    readonly property var bar: Plasmoid.containment
    readonly property var panelWindow: root.Window.window
    readonly property bool clearBar: !!bar && bar.location === PlasmaCore.Types.TopEdge
                                     && (KSvg.ImageSet.imageSetName === "MothershipGlass"
                                         || /^MothershipGlass(Day|Night)Clear[AB]$/.test(KSvg.ImageSet.imageSetName))

    // The shell uses backgroundHints for both the SVG surface and the compositor's
    // blur request. Changing opacity alone would also theme applet popups as solid.
    Binding {
        target: root.bar
        property: "backgroundHints"
        value: PlasmaCore.Types.NoBackground
        when: root.clearBar
        restoreMode: Binding.RestoreBindingOrValue
    }
    ClearPanelText {
        outline: root.clearBar
        active: root.clearBar && KSvg.ImageSet.imageSetName.startsWith("MothershipGlassDay")
        panel: {
            let host = root.parent
            while (host && !(host instanceof ContainmentItem)) host = host.parent
            return host
        }
    }

    function reportStatus() {
        if (!root.bar) return
        console.info("Mothership Clear Menu Bar", "panel", root.bar.id,
                     "style", KSvg.ImageSet.imageSetName, "clear", root.clearBar,
                     "background", root.bar.backgroundHints,
                     "panel window", root.panelWindow?.backgroundHints,
                     "opaque popups", !!(root.bar.containmentDisplayHints & PlasmaCore.Types.ContainmentPrefersOpaqueBackground))
    }
    onClearBarChanged: Qt.callLater(reportStatus)
    Component.onCompleted: Qt.callLater(reportStatus)
}
