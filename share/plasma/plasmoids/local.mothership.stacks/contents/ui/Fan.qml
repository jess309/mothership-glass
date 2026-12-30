// SPDX-License-Identifier: GPL-3.0-only
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls as C
import "Files.js" as Files

FocusScope {
    id: fan
    property var rows: []
    property bool desktop: false
    property bool down: false
    property real availableHeight: Screen.desktopAvailableHeight
    property int current: -1
    property string selectedPath: ""
    property int page: 0
    property bool shown: false
    readonly property int capacity: desktop ? Math.max(1, Math.min(12, Math.floor((availableHeight - 22) / 66))) : rows.length
    readonly property bool paged: rows.length > capacity
    readonly property int pageSize: paged ? Math.max(1, Math.min(12, Math.floor((availableHeight - 64) / 66))) : capacity
    readonly property int lastPage: paged ? Math.ceil(rows.length / pageSize) - 1 : 0
    readonly property int first: Math.min(page,lastPage) * pageSize
    readonly property int count: Math.min(pageSize, rows.length-first)
    // Dock rows start at the popup's midpoint. Leave room for a rotated,
    // highlighted thumbnail on narrow displays.
    readonly property real bend: Math.max(0, Math.min(128, (count-1)*24,
                                              desktop ? width-161 : width/2-44))
    signal chosen(var entry)
    signal previewRequested(string path)
    signal menuRequested(var entry, Item target, int modifiers)
    signal dismiss()
    width: Math.min(550, Screen.desktopAvailableWidth - 18)
    height: count * 66 + 22 + (paged ? 42 : 0)

    function reveal(restorePath = "") {
        page = 0
        current = restorePath ? rows.findIndex(row => row.path.toString() === restorePath) : -1
        forceActiveFocus()
        shown = true
    }
    function choose() {
        if (current >= 0 && current < count) chosen(rows[first+current])
    }
    function move(step) {
        if (!count) return
        const i = current < 0 ? (step > 0 ? first : first+count-1)
                              : (first+current+step+rows.length) % rows.length
        page = Math.floor(i / pageSize)
        current = i % pageSize
    }
    function turn(step) {
        page = Math.max(0, Math.min(lastPage, page+step))
        current = -1
    }
    onLastPageChanged: if (page > lastPage) page = lastPage
    onCountChanged: if (current >= count) current = -1
    // A refresh can keep the same delegate count but put a different file
    // under the selection. Enter must never open that replacement.
    onCurrentChanged: selectedPath = current < 0 ? "" : rows[first+current]?.path?.toString() ?? ""
    onFirstChanged: current = -1
    onRowsChanged: if (current >= 0 && rows[first+current]?.path?.toString() !== selectedPath) current = -1
    Keys.onEscapePressed: dismiss()
    Keys.onReturnPressed: choose()
    Keys.onEnterPressed: choose()
    Keys.onSpacePressed: event => {
        if (event.isAutoRepeat || Drag.active || current < 0) return
        if (desktop) choose()
        else if (!rows[current]?.openFolder && selectedPath) previewRequested(selectedPath)
    }
    Keys.onUpPressed: move(down ? -1 : 1)
    Keys.onDownPressed: move(down ? 1 : -1)
    Keys.onTabPressed: move(1)
    Keys.onBacktabPressed: move(-1)
    Keys.onPressed: event => {
        if (event.key === Qt.Key_PageUp || event.key === Qt.Key_PageDown) {
            turn(event.key === Qt.Key_PageDown ? 1 : -1)
            event.accepted = true
        }
    }

    // Own the native drag here so a folder refresh can replace individual
    // delegates without invalidating the drag source. The destination handles
    // the file operation. A cancelled drag never activates the file.
    Drag.dragType: Drag.Automatic
    Drag.supportedActions: Qt.CopyAction | Qt.MoveAction | Qt.LinkAction
    Drag.proposedAction: Qt.CopyAction
    Drag.hotSpot: Qt.point(24, 24)
    Drag.onDragFinished: action => {
        if (action !== Qt.IgnoreAction) fan.dismiss()
    }
    // The dock's Wayland popup receives clicks outside its visible bounds.
    // Desktop stacks have their own outside click area behind the piles.
    MouseArea {
        enabled: !fan.desktop
        anchors.fill: parent
        anchors.margins: -Math.max(Screen.desktopAvailableWidth, Screen.desktopAvailableHeight,
                                  Screen.width, Screen.height)
        onPressed: fan.dismiss()
    }
    WheelHandler {
        enabled: fan.paged
        acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad
        property real delta: 0
        onWheel: event => {
            delta += event.pixelDelta.y || event.angleDelta.y
            if (Math.abs(delta) >= 100) {
                fan.turn(delta < 0 ? 1 : -1)
                delta = 0
            }
        }
    }
    Repeater {
        model: fan.count
        delegate: FanRow {
            id: row
            required property int index
            readonly property real t: index / Math.max(1,fan.count-1)
            readonly property real curve: fan.bend * t*t
            property real progress: 0
            desktop: fan.desktop
            entry: fan.rows[fan.first + index]
            highlighted: fan.current === index
            angle: t * (fan.desktop && !fan.down ? -17 : 17)
            width: fan.desktop ? Math.min(410, fan.width-curve) : fan.width/2 + 30
            x: fan.desktop ? fan.width-width + 92*(1-progress) - curve*progress : progress*curve
            y: fan.down ? 11 + index * height * progress : fan.height - 77 - index * height * progress
            opacity: progress
            scale: 0.55 + 0.45 * progress
            transformOrigin: Item.Right
            z: fan.count - index
            enabled: progress > 0.8
            function animate() {
                enter.stop()
                progress = 0
                if (fan.shown) enter.start()
            }
            Component.onCompleted: animate()
            Connections { target: fan; function onShownChanged() { row.animate() } }
            SequentialAnimation {
                id: enter
                PauseAnimation { duration: row.index * 22 }
                NumberAnimation { target: row; property: "progress"; to: 1; duration: 230; easing.type: Easing.OutCubic }
            }
            onHovered: inside => {
                if (inside) fan.current = index
                else if (highlighted) fan.current = -1
            }
            onChosen: fan.chosen(entry)
            onMenuRequested: modifiers => fan.menuRequested(entry, row, modifiers)
            onDragRequested: (path, preview) => {
                fan.Drag.mimeData = Files.dragData(path)
                fan.Drag.imageSource = preview
                fan.Drag.active = true
            }
        }
    }
    Rectangle {
        id: pager
        visible: fan.paged
        height: 34
        width: Math.min(fan.width, range.implicitWidth + 80)
        x: Math.max(0, fan.width - width - Math.max(0, fan.bend - 16))
        y: fan.down ? fan.height - height - 5 : 5
        radius: height/2
        color: "#eb1b202e"
        border.color: "#42ffffff"
        Text {
            id: range
            anchors.centerIn: parent
            width: parent.width - 68
            horizontalAlignment: Text.AlignHCenter
            elide: Text.ElideMiddle
            text: (fan.first+1) + "–" + (fan.first+fan.count) + " of " + fan.rows.length
            font.pixelSize: 13
            color: "white"
        }
        Repeater {
            model: 2
            delegate: C.ToolButton {
                required property int index
                width: 32; height: 32
                x: index ? pager.width-width-2 : 2
                y: 1
                focusPolicy: Qt.NoFocus
                icon.name: index ? "go-next-symbolic" : "go-previous-symbolic"
                icon.color: "white"
                icon.width: 16; icon.height: 16
                enabled: index ? fan.page < fan.lastPage : fan.page > 0
                Accessible.name: index ? "Next files" : "Previous files"
                onClicked: fan.turn(index ? 1 : -1)
            }
        }
    }
}
