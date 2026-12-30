// SPDX-License-Identifier: GPL-3.0-only
pragma ComponentBehavior: Bound
import QtQuick
import QtCore
import org.kde.kirigami as K
import "Files.js" as Files

Item {
    id: stacks
    property var view: null
    readonly property var files: view?.model ?? null
    readonly property url desktopFolder: StandardPaths.writableLocation(StandardPaths.DesktopLocation)
    property var groups: []
    property string stackGroups: ""
    readonly property var extensions: Files.extensions(stackGroups)
    onExtensionsChanged: Qt.callLater(rebuild)
    property string expanded: ""
    readonly property int selectedIndex: groups.findIndex(g => g.title === expanded)
    readonly property var group: groups[selectedIndex] ?? null
    // Keep Folder View accessible if the columns leave no room for a fan.
    readonly property bool ready: !!view && !!view.parent && groups.length > 0
                                  && column.x >= 164 && overlay.height > 180
    onReadyChanged: if (!ready) expanded = ""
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
                expanded = ""
                groups = []
                return
            }
            const directory = files.data(idx, directoryRole)
            const title = Files.category(name, directory, extensions)
            let g = next.find(x => x.title === title)
            if (!g) {
                g = {title, entries: []}
                next.push(g)
            }
            const path = Files.localUrl(url, desktopFolder)
            g.entries.push({name, row: i, url: url.toString(), path,
                icon: files.data(idx,Qt.DecorationRole) || Files.icon(Files.kind(name, directory)),
                image: path.toString().startsWith("file:") && Files.preview(name,title)})
        }
        const first = ["Screenshots","Images","Documents","PDFs","Folders"]
        function rank(g) { const i = first.indexOf(g.title); return i < 0 ? 9 : i }
        next.sort((a,b) => rank(a)-rank(b) || a.title.localeCompare(b.title))
        // Spectacle puts its timestamp in the filename. Keep the newest
        // captures next to the pile without reordering the Folder View model.
        const captures = next.find(g => g.title === "Screenshots")
        if (captures) captures.entries.sort((a,b) => b.name.localeCompare(a.name))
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
        if (expanded) fan.reveal()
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
        Item {
            id: column
            anchors.right: parent.right
            anchors.top: parent.top
            anchors.bottom: parent.bottom
            anchors.margins: 14
            // Keep the selected pile and fan aligned through model resets
            // and screen-size changes, including multi-column desktops.
            readonly property int perColumn: Math.max(1, Math.floor(height / 102))
            width: Math.ceil(stacks.groups.length / perColumn) * 110
            Repeater {
                id: piles
                model: stacks.groups
                delegate: Item {
                    id: pile
                    required property var modelData
                    required property int index
                    width: 110; height: 102
                    x: column.width - width * (1 + Math.floor(index / column.perColumn))
                    y: height * (index % column.perColumn)
                    activeFocusOnTab: true
                    readonly property bool selected: stacks.expanded === modelData.title
                    Accessible.role: Accessible.Button
                    Accessible.name: modelData.title + ", " + modelData.entries.length
                    Accessible.onPressAction: stacks.toggle(modelData.title)
                    Keys.onEnterPressed: stacks.toggle(modelData.title)
                    Keys.onReturnPressed: stacks.toggle(modelData.title)
                    Keys.onSpacePressed: stacks.toggle(modelData.title)
                    Keys.onEscapePressed: stacks.expanded = ""
                    Rectangle {
                        anchors.fill: parent
                        anchors.margins: 3
                        radius: 15
                        color: pile.selected ? "#4d4675b4" : "#40202c43"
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
                        width: parent.width - 6
                        horizontalAlignment: Text.AlignHCenter
                        textFormat: Text.PlainText
                        elide: Text.ElideRight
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
        Fan {
            id: fan
            desktop: true
            visible: !!stacks.group
            rows: stacks.group?.entries ?? []
            readonly property real originY: column.y + (Math.max(0, stacks.selectedIndex) % column.perColumn) * 102 + 42
            availableHeight: down ? overlay.height - originY + 30 : originY + 30
            down: originY < overlay.height/2
            width: Math.max(140, Math.min(540, column.x - 24))
            x: Math.max(8, column.x - width - 10)
            y: Math.max(14, Math.min(overlay.height-height-14,
                                    down ? originY-44 : originY-height+44))
            onVisibleChanged: if (!visible) shown = false
            onChosen: entry => stacks.activate(entry, null, 0)
            onMenuRequested: (entry, target, modifiers) => stacks.activate(entry, target, modifiers)
            onDismiss: {
                if (activeFocus) piles.itemAt(stacks.selectedIndex)?.forceActiveFocus()
                stacks.expanded = ""
            }
        }
    }
}
