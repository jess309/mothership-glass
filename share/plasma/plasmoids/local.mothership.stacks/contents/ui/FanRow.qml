// SPDX-License-Identifier: GPL-3.0-only
pragma ComponentBehavior: Bound
import QtQuick
import org.kde.kirigami as K

Item {
    id: row
    required property var entry
    required property bool highlighted
    required property real angle
    required property bool desktop
    signal hovered(bool inside)
    signal chosen()
    signal menuRequested(int modifiers)
    signal dragRequested(url path, url preview)
    height: 66

    Rectangle {
        id: pill
        anchors.right: parent.right
        anchors.rightMargin: 69
        anchors.verticalCenter: parent.verticalCenter
        width: Math.min(row.width - 75, caption.implicitWidth + 2)
        height: 33; radius: 11
        color: row.highlighted ? "#ed2174db" : "#e51b202e"
        border.color: row.highlighted ? "#9bcaff" : "#42ffffff"
        Text {
            id: caption
            anchors.fill: parent
            anchors.margins: 1
            leftPadding: 11; rightPadding: 11
            text: row.entry?.name ?? ""
            textFormat: Text.PlainText
            font.pixelSize: 14
            font.weight: row.entry?.openFolder ? Font.DemiBold : Font.Medium
            color: "white"
            verticalAlignment: Text.AlignVCenter
            elide: Text.ElideMiddle
        }
    }
    Item {
        id: art
        anchors.right: parent.right
        anchors.rightMargin: 5
        anchors.verticalCenter: parent.verticalCenter
        width: 50; height: 50
        rotation: row.angle
        scale: row.highlighted ? 1.15 : 1
        Behavior on scale { NumberAnimation { duration: 100 } }
        K.Icon {
            anchors.fill: parent
            source: row.entry?.icon ?? ""
            visible: picture.status !== Image.Ready
        }
        Rectangle {
            anchors.centerIn: parent
            width: picture.paintedWidth + 6; height: picture.paintedHeight + 6
            color: "#f7fafb"; radius: 3
            visible: picture.status === Image.Ready
        }
        Image {
            id: picture
            anchors.fill: parent
            asynchronous: true
            sourceSize: Qt.size(128,128)
            fillMode: Image.PreserveAspectFit
            source: row.entry?.image ? row.entry.path : ""
        }
    }
    MouseArea {
        id: pointer
        anchors.fill: parent
        anchors.leftMargin: pill.x - 3
        hoverEnabled: true
        acceptedButtons: row.desktop ? Qt.LeftButton | Qt.RightButton : Qt.LeftButton
        cursorShape: Qt.PointingHandCursor
        preventStealing: true
        property point origin
        property var pressedFile
        // Folder View replaces entry objects when thumbnails arrive. Accept
        // that refresh only while the same file is still under the pointer.
        readonly property bool sameFile: !!pressedFile?.path && !!row.entry?.path
                                         && pressedFile.path.toString() === row.entry.path.toString()
        property var preview
        property bool dragged: false
        onEntered: row.hovered(true)
        onExited: row.hovered(false)
        onPressed: mouse => {
            dragged = false
            pressedFile = row.entry
            origin = mapToItem(null, mouse.x, mouse.y)
            preview = null
            if (mouse.button === Qt.LeftButton && pressedFile && !pressedFile.openFolder)
                art.grabToImage(result => { if (pointer.pressed) pointer.preview = result })
        }
        onPositionChanged: mouse => {
            if (!pressed || dragged || !(mouse.buttons & Qt.LeftButton) || pressedFile?.openFolder) return
            const pos = mapToItem(null, mouse.x, mouse.y)
            if (Math.abs(pos.x-origin.x) + Math.abs(pos.y-origin.y) < pointer.drag.threshold) return
            dragged = true
            if (sameFile)
                row.dragRequested(pressedFile.path, preview?.url ?? "")
        }
        onClicked: mouse => {
            if (dragged || !sameFile) return
            if (mouse.button === Qt.RightButton) row.menuRequested(mouse.modifiers)
            else row.chosen()
        }
        Accessible.role: Accessible.Button
        Accessible.name: caption.text
        Accessible.onPressAction: row.chosen()
    }
}
