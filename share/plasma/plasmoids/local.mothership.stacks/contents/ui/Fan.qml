// SPDX-License-Identifier: GPL-3.0-only
pragma ComponentBehavior: Bound
import QtQuick
import org.kde.kirigami as K
FocusScope {
    id: fan
    property var rows: []
    property int current: -1
    property bool shown: false
    signal chosen(url path)
    signal dismiss()
    width: Math.min(550, Screen.desktopAvailableWidth - 18)
    height: rows.length * 66 + 22
    function reveal() {
        current = -1
        forceActiveFocus()
        shown = true
    }
    function choose() {
        if (current >= 0 && current < rows.length) chosen(rows[current].path)
    }
    Keys.onEscapePressed: dismiss()
    Keys.onReturnPressed: choose()
    Keys.onEnterPressed: choose()
    Keys.onSpacePressed: choose()
    Keys.onUpPressed: current = (current + 1) % rows.length
    Keys.onDownPressed: current = current <= 0 ? rows.length-1 : current-1
    Keys.onTabPressed: current = (current + 1) % rows.length
    // A native popup can receive clicks on other Plasma surfaces in its own
    // coordinates, outside its visible bounds. Only the input area extends.
    MouseArea {
        anchors.fill: parent
        anchors.margins: -Math.max(Screen.desktopAvailableWidth, Screen.desktopAvailableHeight,
                                  Screen.width, Screen.height)
        onPressed: fan.dismiss()
    }
    Repeater {
        model: fan.rows
        delegate: Item {
            id: row
            required property int index
            required property var modelData
            readonly property real t: index / Math.max(1,fan.rows.length-1)
            readonly property bool highlight: fan.current === index
            readonly property bool openFolder: index === fan.rows.length-1
            readonly property real curve: Math.min(128, (fan.rows.length-1)*24) * t*t
            property real progress: 0
            width: fan.width/2 + 30
            height: 66
            x: progress * curve
            y: fan.height - 75 - index * height * progress
            opacity: progress
            scale: 0.55 + 0.45 * progress
            transformOrigin: Item.Right
            z: fan.rows.length - index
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
            Rectangle {
                id: pill
                anchors.right: parent.right
                anchors.rightMargin: 69
                anchors.verticalCenter: parent.verticalCenter
                width: Math.min(row.width - 75, caption.implicitWidth + 24)
                height: 33; radius: 11
                color: row.highlight ? "#ed2174db" : "#e51b202e"
                border.color: row.highlight ? "#9bcaff" : "#42ffffff"
                Text {
                    id: caption
                    anchors.fill: parent
                    anchors.margins: 1
                    leftPadding: 11; rightPadding: 11
                    text: row.modelData.name
                    textFormat: Text.PlainText
                    font.pixelSize: 14
                    font.weight: row.openFolder ? Font.DemiBold : Font.Medium
                    color: "white"
                    verticalAlignment: Text.AlignVCenter
                    elide: Text.ElideMiddle
                }
            }
            Item {
                anchors.right: parent.right
                anchors.rightMargin: 5
                anchors.verticalCenter: parent.verticalCenter
                width: 50; height: 50
                rotation: row.t * 17
                scale: row.highlight ? 1.15 : 1
                Behavior on scale { NumberAnimation { duration: 100 } }
                K.Icon {
                    anchors.fill: parent
                    source: row.modelData.icon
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
                    source: row.modelData.image ? row.modelData.path : ""
                }
            }
            MouseArea {
                anchors.fill: parent
                anchors.leftMargin: pill.x - 3
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onEntered: fan.current = row.index
                onExited: if (row.highlight) fan.current = -1
                onClicked: fan.chosen(row.modelData.path)
                Accessible.role: Accessible.Button
                Accessible.name: row.modelData.name
                Accessible.onPressAction: fan.chosen(row.modelData.path)
            }
        }
    }
}
