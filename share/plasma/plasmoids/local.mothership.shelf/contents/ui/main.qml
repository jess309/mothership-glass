// SPDX-License-Identifier: GPL-3.0-only
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import org.kde.ksvg as KSvg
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

    property Item icons: null
    property bool shelf: false
    readonly property var bar: Plasmoid.containment
    readonly property bool onDock: !!bar && bar.location === PlasmaCore.Types.BottomEdge
    readonly property bool gpu: GraphicsInfo.api !== GraphicsInfo.Software
                               && GraphicsInfo.api !== GraphicsInfo.Unknown
    KSvg.Svg {
        id: panel
        imagePath: "widgets/panel-background"
        onRepaintNeeded: Qt.callLater(root.resolve)
    }
    function resolve() {
        let host = root.parent
        while (host && !(host instanceof ContainmentItem))
            host = host.parent
        const tasks = onDock ? bar.applets.filter(a => a.pluginName === "org.kde.plasma.icontasks") : []
        shelf = panel.hasElement("mothership-shelf")
        const managed = shelf || /^MothershipGlass((Day|Night)(Clear|Tinted)[AB])?$/.test(KSvg.ImageSet.imageSetName)
        icons = (managed && host && tasks.length === 1) ? (host as ContainmentItem).itemFor(tasks[0]) : null
        console.info("Mothership dock reflection", "shelf", shelf, "gpu", gpu,
                     "source", icons?.width ?? 0, icons?.height ?? 0, "host", !!host)
    }
    Connections {
        target: root.bar
        function onAppletsChanged() { Qt.callLater(root.resolve) }
    }
    onParentChanged: Qt.callLater(resolve)
    onOnDockChanged: Qt.callLater(resolve)
    Component.onCompleted: Qt.callLater(resolve)
    Loader {
        active: root.onDock && root.shelf && root.gpu && !!root.icons
        sourceComponent: Reflection { icons: root.icons }
        onLoaded: console.info("Mothership reflection ready", (item as Item).width, (item as Item).height)
    }
    Loader {
        active: root.onDock && !!root.icons
        sourceComponent: Contours {
            icons: root.icons
            wave: Plasmoid.configuration.dockWave
            hoverEffects: root.shelf && root.gpu
        }
    }
}
