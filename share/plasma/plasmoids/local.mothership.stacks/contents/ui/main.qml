// SPDX-License-Identifier: GPL-3.0-only
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import QtQml.Models
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.kirigami as K

PlasmoidItem {
    id: root
    readonly property var surface: Plasmoid.containment
    readonly property bool dock: surface?.location === PlasmaCore.Types.BottomEdge
    readonly property bool desktop: surface?.pluginName === "org.kde.plasma.folder"
    readonly property bool fan: dock && Plasmoid.configuration.downloadsFan
    readonly property bool quiet: dock && Plasmoid.configuration.quietHover
    readonly property bool editing: !!surface?.corona?.editMode
    readonly property bool visibleInLayout: fan || editing
    property var host: null
    property var tasks: null
    property var launcher: null
    readonly property var view: desktop ? host?.folderViewLayer?.view ?? null : null

    function resolve() {
        let p = root.parent
        while (p && !(p instanceof ContainmentItem)) p = p.parent
        host = p
        if (!p || !dock) return
        function find(id) {
            const applets = surface.applets.filter(a => a.pluginName === id)
            return applets.length === 1 ? p.itemFor(applets[0]) : null
        }
        tasks = find("org.kde.plasma.icontasks")
        launcher = find("org.kde.plasma.kickerdash")
    }
    Connections {
        target: root.surface
        function onAppletsChanged() { Qt.callLater(root.resolve) }
    }
    onParentChanged: Qt.callLater(resolve)
    onDockChanged: Qt.callLater(resolve)
    onDesktopChanged: Qt.callLater(resolve)
    Component.onCompleted: Qt.callLater(resolve)
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    Plasmoid.status: visibleInLayout ? PlasmaCore.Types.ActiveStatus : PlasmaCore.Types.HiddenStatus
    Layout.minimumWidth: dock ? (visibleInLayout ? 56 : 0) : 0
    Layout.preferredWidth: dock ? (visibleInLayout ? 58 : 0) : 80
    Layout.maximumWidth: dock ? (visibleInLayout ? 64 : 0) : 100
    toolTipMainText: ""
    toolTipSubText: ""
    preferredRepresentation: fullRepresentation
    fullRepresentation: Item {
        implicitWidth: root.visibleInLayout ? 58 : 0
        implicitHeight: root.visibleInLayout ? 56 : 0
        Loader {
            anchors.fill: parent
            active: root.fan
            source: "Downloads.qml"
        }
        K.Icon {
            anchors.fill: parent
            visible: root.editing && !root.fan
            source: root.desktop ? "folder-pictures" : "preferences-system"
        }
    }
    // Only the hover tooltip changes. Let explicit grouped clicks use Plasma's own UI.
    Instantiator {
        id: suppression
        model: root.quiet ? (root.tasks?.taskList?.children.filter(t => t.isIcon && !t.inPopup && t instanceof PlasmaCore.ToolTipArea) ?? []) : []
        delegate: QtObject {
            id: entry
            required property var modelData
            property Binding mute: Binding {
                target: entry.modelData
                property: "active"
                value: false
                when: root.quiet && !!entry.modelData && root.tasks?.toolTipOpenedByClick !== entry.modelData
                restoreMode: Binding.RestoreBindingOrValue
            }
        }
    }
    Binding {
        target: root.launcher
        property: "toolTipMainText"
        value: ""
        when: root.quiet && !!root.launcher
        restoreMode: Binding.RestoreBindingOrValue
    }
    Loader {
        id: stacks
        active: root.desktop && !root.editing && Plasmoid.configuration.desktopStacks && !!root.view
        source: "Desktop.qml"
        onLoaded: {
            item.stackGroups = Qt.binding(() => Plasmoid.configuration.stackGroups)
            item.view = Qt.binding(() => root.view)
        }
    }
}
