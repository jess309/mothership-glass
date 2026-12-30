// SPDX-License-Identifier: GPL-3.0-only
pragma ComponentBehavior: Bound
import QtQuick
import QtTest
import org.kde.taskmanager as Tasks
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
        property var overview: []
        function activateWindowView(ids) { overview = ids }
        property int clicks: 0
        property int drags: 0
        Item {
            anchors.fill: parent
            id: delegateItem
            property string appId: "test"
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
                K.Icon { id: appIcon; anchors.fill: parent; source: "preferences-system" }
            }
            HoverHandler { id: pointer; property bool containsMouse: hovered }
            TapHandler { onTapped: ++tasks.clicks }
            DragHandler { target: null; onActiveChanged: if (active) ++tasks.drags }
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
            DropArea {
                id: dropTarget
                anchors.fill: parent
                property int drops: 0
                onDropped: event => { ++drops; event.acceptProposedAction() }
            }
            K.Icon { id: can; anchors.fill: parent }
            PlasmaCore.ToolTipArea { anchors.fill: parent }
        }
    }
    Item { id: dragSource; width: 1; height: 1; Drag.supportedActions: Qt.CopyAction }
    Loader { id: effects; sourceComponent: Shelf.Contours { icons: tasks } }
    Component { id: downloadButton; Stacks.Downloads { visible: false } }
    TestCase {
        name: "DockHover"
        when: windowShown
        function test_download_limit() {
            const button = createTemporaryObject(downloadButton, panel)
            // Reserve the last row for Open Downloads even on a short display.
            for (const [room, limit] of [[88,0], [153,0], [154,1], [220,2]]) {
                button.height = panel.Screen.desktopAvailableHeight - 48 - room
                compare(button.limit, limit)
                verify((button.limit + 1) * 66 + 22 <= room)
            }
        }
        function test_overview() {
            const original = effects.item.windows
            effects.item.windows = {
                count: 4, makeModelIndex: i => i,
                data: (i, role) => {
                    if (role === Tasks.AbstractTasksModel.IsWindow) return i !== 3
                    if (role === Tasks.AbstractTasksModel.AppId) return i === 1 ? "other" : "editor"
                    if (role === Tasks.AbstractTasksModel.WinIdList) return [100+i]
                }
            }
            delegateItem.appId = "editor"
            mouseClick(tasks, 24, 24)
            compare(tasks.clicks, 1)
            compare(tasks.overview.length, 0)
            mousePress(tasks, 24, 24)
            tryCompare(tasks, "overview", [100,102], 1800)
            mouseRelease(tasks, 24, 24)
            compare(tasks.clicks, 1)
            tasks.overview = []
            mousePress(tasks, 24, 24)
            mouseMove(tasks, 52, 24)
            mouseMove(tasks, 72, 24)
            mouseRelease(tasks, 72, 24)
            compare(tasks.drags, 1)
            compare(tasks.overview.length, 0)
            delegateItem.appId = "unopened"
            effects.item.showWindows(delegateItem)
            compare(tasks.overview.length, 0)
            effects.item.windows = original
        }
        function test_settings_icon() {
            const gear = "mothership-gear"
            effects.item.settingsIcon = gear
            for (let app of ["systemsettings", "org.kde.systemsettings", "kdesystemsettings"]) {
                delegateItem.appId = app
                tryVerify(() => appIcon.source.toString() === gear.toString())
                compare(appIcon.isMask, false)
                delegateItem.appId = "test"
                tryCompare(appIcon, "source", "preferences-system")
            }
            effects.item.settingsIcon = ""
            delegateItem.appId = "systemsettings"
            compare(appIcon.source, "preferences-system")
        }
        function test_trash_drop_area() {
            // Exercise both ends of the slot with a synthetic, file-free drag.
            for (const edge of [1, bin.width - 2]) {
                dragSource.x = bin.x + edge
                dragSource.y = bin.y + edge
                const count = dropTarget.drops
                dragSource.Drag.active = true
                tryCompare(dropTarget, "containsDrag", true)
                dragSource.Drag.drop()
                compare(dropTarget.drops, count + 1)
            }
        }
        function test_wave() {
            const folder = downloads.item.children.find(c => c instanceof K.Icon)
            mouseMove(dash, 28, 28)
            tryCompare(launcher, "scale", 1.08)
            compare(box.scale, 1)
            compare(folder.scale, 1)
            effects.item.wave = true
            mouseMove(dash, 30, 28)
            tryVerify(() => folder.scale > 1.01 && box.scale > 1.01)
            compare(can.scale, 1)
            mouseMove(stack, 28, 28)
            tryVerify(() => Math.abs(folder.scale - 1.08) < 0.001 && can.scale > 1.01)
            compare(stack.width, 56)
            compare(bin.x, 220)
            compare(dropTarget.width, 56)
            mouseMove(panel, 340, 80)
            for (const art of [box, launcher, folder, can]) tryCompare(art, "scale", 1)
            effects.item.wave = false
        }
        function test_zoom() {
            const folder = downloads.item.children.find(c => c instanceof K.Icon)
            const artwork = [box, launcher, folder, can]
            const slots = [tasks, dash, stack, bin]
            mouseMove(panel, 340, 80)
            tryCompare(can, "scale", 1)
            for (let i = 0; i < slots.length; ++i) {
                mouseMove(slots[i], 28, 28)
                tryVerify(() => Math.abs(artwork[i].scale - 1.08) < 0.0001, 1500, slots[i].pluginName || "app")
                compare(slots[i].scale, 1)
                compare(slots[i].width, 56)
                mouseMove(panel, 340, 80)
                tryCompare(artwork[i], "scale", 1)
            }
            effects.active = false
            tryCompare(can, "scale", 1)
        }
    }
}
