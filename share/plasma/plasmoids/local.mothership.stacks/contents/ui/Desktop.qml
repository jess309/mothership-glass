// SPDX-License-Identifier: GPL-3.0-only
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls as C
import org.kde.kirigami as K
import "Files.js" as Files

Item {
    id: stacks
    property var view: null
    readonly property var files: view?.model ?? null
    property var groups: []
    property string expanded: ""
    readonly property var group: groups.find(g => g.title === expanded) ?? null
    readonly property bool ready: !!view && !!view.parent && groups.length > 0
                                  && overlay.width > 260 && overlay.height > 180
    // Plasma FolderModel data roles. Each index is revalidated before activation.
    readonly property int directoryRole: Qt.UserRole + 3
    readonly property int urlRole: Qt.UserRole + 6
    function rebuild() {
        let next = []
        const n = files?.rowCount() ?? 0
        for (let i=0; i<n; i++) {
            const idx = files.index(i,0)
            const name = files.data(idx, Qt.DisplayRole)
            const url = files.data(idx, urlRole)
            if (!name || !url || !url.toString()) {
                groups = []
                return
            }
            const title = Files.kind(name, files.data(idx,directoryRole))
            let g = next.find(x => x.title === title)
            if (!g) {
                g = {title, entries: []}
                next.push(g)
            }
            g.entries.push({name, row: i, url: url.toString(), icon: files.data(idx,Qt.DecorationRole)})
        }
        const first = ["Screenshots","Images","Documents","PDFs","Folders"]
        function rank(g) { const i = first.indexOf(g.title); return i < 0 ? 9 : i }
        next.sort((a,b) => rank(a)-rank(b) || a.title.localeCompare(b.title))
        groups = next
        if (!group) expanded = ""
    }
    function activate(file, target, modifiers) {
        if (!files || !file || file.row >= files.rowCount() ||
            files.data(files.index(file.row,0), urlRole)?.toString() !== file.url) {
            rebuild()
            return
        }
        files.clearSelection()
        if (target) {
            files.setSelected(file.row)
            files.openContextMenu(target, modifiers)
        } else {
            expanded = ""
            files.run(file.row)
        }
    }
    function toggle(title) {
        expanded = expanded === title ? "" : title
        if (expanded) {
            grid.currentIndex = 0
            grid.positionViewAtBeginning()
            grid.forceActiveFocus()
        }
    }
    onFilesChanged: Qt.callLater(rebuild)
    Connections {
        target: stacks.files
        function onRowsInserted() { Qt.callLater(stacks.rebuild) }
        function onRowsRemoved() { Qt.callLater(stacks.rebuild) }
        function onRowsMoved() { Qt.callLater(stacks.rebuild) }
        function onLayoutChanged() { Qt.callLater(stacks.rebuild) }
        function onModelReset() { Qt.callLater(stacks.rebuild) }
        function onDataChanged(top, bottom, roles) {
            if (!roles.length || roles.includes(Qt.DisplayRole) || roles.includes(stacks.urlRole)
                || roles.includes(stacks.directoryRole) || roles.includes(Qt.DecorationRole))
                Qt.callLater(stacks.rebuild)
        }
    }
    // Hiding the original view retains Plasma's layout, model, and icon positions.
    Binding {
        target: stacks.view
        property: "visible"
        value: false
        when: stacks.ready
        restoreMode: Binding.RestoreBindingOrValue
    }
    Item {
        id: overlay
        parent: stacks.view?.parent ?? null
        anchors.fill: parent
        z: 5
        visible: stacks.ready
        MouseArea {
            anchors.fill: parent
            enabled: !!stacks.group
            onClicked: stacks.expanded = ""
        }
        Flow {
            id: column
            anchors.right: parent.right
            anchors.top: parent.top
            anchors.bottom: parent.bottom
            anchors.margins: 14
            flow: Flow.TopToBottom
            layoutDirection: Qt.RightToLeft
            width: implicitWidth
            Repeater {
                model: stacks.groups
                delegate: Item {
                    id: pile
                    required property var modelData
                    width: 110; height: 102
                    activeFocusOnTab: true
                    readonly property bool selected: stacks.expanded === modelData.title
                    Accessible.role: Accessible.Button
                    Accessible.name: modelData.title + ", " + modelData.entries.length
                    Accessible.onPressAction: stacks.toggle(modelData.title)
                    Keys.onReturnPressed: stacks.toggle(modelData.title)
                    Keys.onSpacePressed: stacks.toggle(modelData.title)
                    Keys.onEscapePressed: stacks.expanded = ""
                    Rectangle {
                        anchors.fill: parent
                        anchors.margins: 3
                        radius: 15
                        color: pile.selected ? "#983268bd" : "#40202c43"
                        border.color: "#4dffffff"
                        visible: pile.selected || over.containsMouse || pile.activeFocus
                    }
                    Repeater {
                        model: Math.min(pile.modelData.entries.length, 3)
                        delegate: K.Icon {
                            required property int index
                            width: 53; height: 53
                            x: 27 + index * 4; y: 15 - index * 3
                            z: 3-index
                            rotation: -4 + index * (over.containsMouse ? 12 : 7)
                            Behavior on rotation { NumberAnimation { duration: 130 } }
                            source: pile.modelData.entries[index].icon || Files.icon(pile.modelData.title)
                        }
                    }
                    Rectangle {
                        x: 68; y: 7; z: 4
                        height: 22; width: Math.max(22, counter.implicitWidth + 12)
                        color: "#f4264879"; radius: height/2
                        border.color: "#9fc9fa"
                        Text {
                            id: counter
                            anchors.centerIn: parent
                            color: "white"; font.pixelSize: 12; font.weight: Font.DemiBold
                            text: pile.modelData.entries.length
                        }
                    }
                    Text {
                        anchors.horizontalCenter: parent.horizontalCenter
                        y: 73; text: pile.modelData.title
                        font.pixelSize: 13; font.weight: Font.DemiBold
                        color: "white"; style: Text.Outline; styleColor: "#aa101728"
                    }
                    MouseArea {
                        id: over
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: stacks.toggle(pile.modelData.title)
                    }
                }
            }
        }
        Rectangle {
            id: card
            anchors.right: column.left
            anchors.top: column.top
            anchors.rightMargin: 10
            readonly property int columns: Math.min(5,Math.max(1,Math.floor((column.x-46)/118)), Math.max(1,grid.count))
            width: columns * 118 + 20
            height: Math.min(column.height, 57+108*Math.ceil(grid.count/columns))
            visible: !!stacks.group
            radius: 20; color: "#f21b2231"; border.color: "#5affffff"
            opacity: visible ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: 130 } }
            Text {
                anchors.left: parent.left; anchors.leftMargin: 15
                y: 13; color: "white"
                font.pixelSize: 14; font.weight: Font.DemiBold
                text: stacks.expanded
            }
            C.ToolButton {
                anchors.right: parent.right; anchors.rightMargin: 8
                y: 6; width: 32; height: 32
                icon.name: "window-close"; icon.color: "white"
                Accessible.name: "Close stack"
                onClicked: stacks.expanded = ""
            }
            GridView {
                id: grid
                x: 10; y: 45
                width: parent.width-20; height: parent.height-55
                cellWidth: 118; cellHeight: 108
                clip: true
                model: stacks.group?.entries ?? []
                boundsBehavior: Flickable.StopAtBounds
                C.ScrollBar.vertical: C.ScrollBar {}
                Keys.onEscapePressed: stacks.expanded = ""
                Keys.onReturnPressed: stacks.activate(model[currentIndex],null,0)
                Keys.onEnterPressed: stacks.activate(model[currentIndex],null,0)
                delegate: Rectangle {
                    id: tile
                    required property var modelData
                    required property int index
                    width: grid.cellWidth-4; height: grid.cellHeight-3
                    radius: 12
                    color: fileMouse.containsMouse ? "#624f95ec" : GridView.isCurrentItem && grid.activeFocus ? "#38ffffff" : "transparent"
                    Accessible.role: Accessible.Button
                    Accessible.name: modelData.name
                    Accessible.onPressAction: stacks.activate(modelData,null,0)
                    K.Icon {
                        width: 52; height: 52; y: 7
                        anchors.horizontalCenter: parent.horizontalCenter
                        source: tile.modelData.icon || Files.icon(stacks.expanded)
                    }
                    Text {
                        anchors.horizontalCenter: parent.horizontalCenter
                        width: parent.width - 8; y: 64
                        color: "white"; font.pixelSize: 13
                        text: tile.modelData.name; textFormat: Text.PlainText
                        horizontalAlignment: Text.AlignHCenter
                        wrapMode: Text.WrapAnywhere; maximumLineCount: 2; elide: Text.ElideMiddle
                    }
                    MouseArea {
                        id: fileMouse
                        anchors.fill: parent
                        hoverEnabled: true
                        acceptedButtons: Qt.LeftButton | Qt.RightButton
                        cursorShape: Qt.PointingHandCursor
                        onClicked: mouse => {
                            grid.currentIndex = tile.index
                            stacks.activate(tile.modelData, mouse.button === Qt.RightButton ? tile : null, mouse.modifiers)
                        }
                    }
                }
            }
        }
    }
}
