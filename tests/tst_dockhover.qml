// SPDX-License-Identifier: GPL-3.0-only
pragma ComponentBehavior: Bound
import QtQuick
import QtTest
import org.kde.kirigami as K
import org.kde.plasma.core as PlasmaCore
import "../share/plasma/plasmoids/local.mothership.shelf/contents/ui" as Shelf
import "../share/plasma/plasmoids/local.mothership.stacks/contents/ui" as Stacks

Item {
    id: panel
    width: 360; height: 100
    readonly property var applets: [dash, stack, bin]
    function itemFor(applet) { return applet }

    component Widget: Item {
        width: 56; height: 56
        required property string pluginName
        property Item fullRepresentationItem
        readonly property var plasmoid: this
    }
    Item {
        id: tasks
        x: 10; width: 56; height: 56
        readonly property QtObject plasmoid: QtObject { readonly property Item containment: panel }
        readonly property Item taskList: tasks
        Item {
            anchors.fill: parent
            readonly property bool isIcon: true
            readonly property bool inPopup: false
            Item {
                readonly property string imagePath: "widgets/tasks"
                readonly property bool isHovered: pointer.containsMouse
                readonly property string basePrefix: "normal"
            }
            Loader {
                id: box
                anchors.fill: parent
                function adjustMargin() {}
                K.Icon { anchors.fill: parent }
            }
            MouseArea { id: pointer; anchors.fill: parent; hoverEnabled: true }
        }
    }
    Widget {
        id: dash
        x: 80; pluginName: "org.kde.plasma.kickerdash"
        fullRepresentationItem: grid
        Item {
            id: grid
            anchors.fill: parent
            K.Icon { id: launcher; anchors.fill: parent }
            MouseArea { anchors.fill: parent; hoverEnabled: true }
        }
    }
    Widget {
        id: stack
        x: 150; pluginName: "local.mothership.stacks"
        fullRepresentationItem: fan
        Item {
            id: fan
            anchors.fill: parent
            Loader { id: downloads; anchors.fill: parent; sourceComponent: Stacks.Downloads {} }
        }
    }
    Widget {
        id: bin
        x: 220; pluginName: "org.kde.plasma.trash"
        fullRepresentationItem: trash
        MouseArea {
            id: trash
            anchors.fill: parent
            // Model KDE's first pointer event reaching only the tooltip.
            hoverEnabled: false
            K.Icon { id: can; anchors.fill: parent }
            PlasmaCore.ToolTipArea { anchors.fill: parent }
        }
    }
    Loader { id: effects; sourceComponent: Shelf.Contours { icons: tasks } }
    TestCase {
        name: "DockHover"
        when: windowShown
        function test_zoom() {
            const folder = downloads.item.children.find(c => c instanceof K.Icon)
            const artwork = [box, launcher, folder, can]
            const slots = [tasks, dash, stack, bin]
            const base = [1, 1, 1, 0.75]
            mouseMove(panel, 340, 80)
            tryCompare(can, "scale", 0.75)
            for (let i = 0; i < slots.length; ++i) {
                mouseMove(slots[i], 28, 28)
                tryVerify(() => Math.abs(artwork[i].scale / base[i] - 1.08) < 0.0001, 1500, slots[i].pluginName || "app")
                compare(slots[i].scale, 1)
                compare(slots[i].width, 56)
                mouseMove(panel, 340, 80)
                tryCompare(artwork[i], "scale", base[i])
            }
            effects.active = false
            tryCompare(can, "scale", 1)
        }
    }
}
