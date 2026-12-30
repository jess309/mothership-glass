// SPDX-License-Identifier: GPL-3.0-only
pragma ComponentBehavior: Bound
import QtQuick
import QtCore
import QtQuick.Templates as T

Column {
    id: editor
    spacing: 8
    Settings {
        id: store
        location: StandardPaths.writableLocation(StandardPaths.GenericConfigLocation) + "/mothership-controls.ini"
        property string order: ""
        property string hidden: ""
    }
    GlassPalette { id: glass }
    readonly property var labels: ({
        wifi: "Wi-Fi", bluetooth: "Bluetooth", network: "Network", focus: "Focus",
        mic: "Microphone", wake: "Hey, Aster", display: "Display", sound: "Sound", media: "Now Playing", tray: "System Tray"
    })
    readonly property var keys: Object.keys(labels)
    readonly property var order: Array.from(new Set(store.order.split(",").filter(k => keys.includes(k)).concat(keys)))
    readonly property var hidden: store.hidden.split(",").filter(k => keys.includes(k))
    readonly property var shown: order.filter(k => !hidden.includes(k))
    property string dragging: ""

    function move(key, index) {
        const next = order.slice()
        const target = Math.max(0, Math.min(next.length - 1, index))
        if (next.indexOf(key) === target) return
        next.splice(next.indexOf(key), 1)
        next.splice(target, 0, key)
        store.order = next.join(",")
    }
    function toggle(key) {
        store.hidden = (hidden.includes(key) ? hidden.filter(k => k !== key) : hidden.concat(key)).join(",")
    }
    function reset() {
        store.hidden = ""
        store.order = ""
    }

    Text {
        width: parent.width
        wrapMode: Text.WordWrap
        font.pixelSize: 13
        color: glass.secondary
        text: "Drag to reorder. Use + or − to show or hide a control."
    }
    Item {
        id: list
        width: parent.width
        height: editor.keys.length * 44
        // Stable delegates keep the pointer grab while their positions change.
        Repeater {
            model: editor.keys
            delegate: Rectangle {
                id: entry
                required property string modelData
                readonly property int position: editor.order.indexOf(modelData)
                readonly property bool included: !editor.hidden.includes(modelData)
                readonly property bool held: editor.dragging === modelData
                width: list.width
                height: 40
                radius: 11
                z: held ? 1 : 0
                color: held ? "#316ed4" : glass.hover
                y: held ? handle.offset : position * 44
                Behavior on y { enabled: !entry.held; NumberAnimation { duration: 120; easing.type: Easing.OutCubic } }
                T.Button {
                    id: change
                    objectName: "visibility-" + entry.modelData
                    width: 42; height: parent.height
                    Accessible.name: (entry.included ? "Hide " : "Show ") + editor.labels[entry.modelData]
                    background: Rectangle {
                        radius: 11
                        color: change.visualFocus || change.hovered ? glass.hover : "transparent"
                    }
                    contentItem: Text {
                        text: entry.included ? "−" : "+"
                        font.pixelSize: 21
                        color: entry.held ? "white" : glass.primary
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                    }
                    onClicked: editor.toggle(entry.modelData)
                }
                Text {
                    anchors.left: change.right
                    anchors.verticalCenter: parent.verticalCenter
                    text: editor.labels[entry.modelData] + (entry.included ? "" : "  ·  Hidden")
                    font.pixelSize: 14
                    color: entry.held ? "white" : glass.primary
                    opacity: entry.included ? 1 : 0.7
                }
                Text {
                    anchors.right: parent.right
                    anchors.rightMargin: 14
                    anchors.verticalCenter: parent.verticalCenter
                    text: "≡"
                    font.pixelSize: 21
                    color: entry.held ? "white" : glass.secondary
                }
                MouseArea {
                    id: handle
                    objectName: "move-" + entry.modelData
                    anchors.left: change.right
                    anchors.right: parent.right
                    height: parent.height
                    cursorShape: pressed ? Qt.ClosedHandCursor : Qt.OpenHandCursor
                    preventStealing: true
                    activeFocusOnTab: true
                    Accessible.name: "Reorder " + editor.labels[entry.modelData] + " with Up or Down"
                    Keys.onUpPressed: editor.move(entry.modelData, entry.position - 1)
                    Keys.onDownPressed: editor.move(entry.modelData, entry.position + 1)
                    property real pressY
                    property real offset
                    onPressed: mouse => {
                        pressY = mouse.y
                        offset = entry.y
                        editor.dragging = entry.modelData
                    }
                    onPositionChanged: mouse => {
                        if (!pressed) return
                        const next = mapToItem(list, mouse.x, mouse.y).y - pressY
                        offset = Math.max(0, Math.min(list.height - 44, next))
                        editor.move(entry.modelData, Math.round(offset / 44))
                    }
                    onReleased: editor.dragging = ""
                    onCanceled: editor.dragging = ""
                }
            }
        }
    }
    MenuChoice {
        text: "Restore default layout"
        Accessible.role: Accessible.Button
        onClicked: editor.reset()
    }
}
