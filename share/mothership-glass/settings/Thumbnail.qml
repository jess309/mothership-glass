// SPDX-License-Identifier: GPL-3.0-only
import QtQuick
import QtQuick.Controls as C
import org.kde.layershell as Layer

Window {
    id: popup
    width: 256; height: 196
    x: Screen.width - width - 20
    y: Screen.height - height - 98
    flags: Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.WindowDoesNotAcceptFocus
    color: "transparent"
    Layer.Window.anchors: Layer.Window.AnchorRight | Layer.Window.AnchorBottom
    Layer.Window.layer: Layer.Window.LayerOverlay
    Layer.Window.exclusionZone: 0
    Layer.Window.keyboardInteractivity: Layer.Window.KeyboardInteractivityNone
    Layer.Window.scope: "mothership-thumbnail"

    signal annotate()
    readonly property alias capture: image.source
    function present(file: url) {
        image.source = ""
        image.source = file
        visible = true
        timeout.restart()
    }
    onVisibleChanged: if (!visible) image.source = ""
    Timer {
        id: timeout
        interval: 6000
        onTriggered: {
            if (hover.hovered || drag.active || image.Drag.active) restart()
            else popup.hide()
        }
    }
    Rectangle {
        anchors.fill: parent
        anchors.margins: 12
        radius: 16
        color: "#f51b202e"
        border.color: "#65ffffff"
        HoverHandler { id: hover }
        Image {
            id: image
            anchors { top: parent.top; left: parent.left; right: parent.right; margins: 10 }
            height: 118
            fillMode: Image.PreserveAspectFit
            sourceSize: Qt.size(440, 236)
            cache: false
            Accessible.name: "Drag screenshot"
            DragHandler { id: drag; target: null }
            Drag.dragType: Drag.Automatic
            Drag.active: drag.active
            Drag.supportedActions: Qt.CopyAction
            Drag.proposedAction: Qt.CopyAction
            Drag.mimeData: ({"text/uri-list": [popup.capture]})
            Drag.imageSource: source
            Drag.imageSourceSize: Qt.size(140, 90)
            Drag.onDragFinished: action => { if (action === Qt.CopyAction) popup.hide() }
        }
        C.Button {
            anchors { left: parent.left; bottom: parent.bottom; margins: 8 }
            height: 30; width: 160
            text: "Annotate"
            icon.name: "document-edit"
            onClicked: popup.annotate()
        }
        C.ToolButton {
            anchors { right: parent.right; bottom: parent.bottom; margins: 8 }
            height: 30; width: 44
            icon.name: "window-close"
            icon.color: "white"
            Accessible.name: "Dismiss screenshot"
            onClicked: popup.hide()
        }
    }
}
