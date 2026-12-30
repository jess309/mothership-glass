// SPDX-License-Identifier: GPL-3.0-only
import QtQuick
import QtQuick.Templates as T

Surface {
    id: row
    GlassPalette { id: glass }
    property string title
    property string detail
    property string glyph
    property string actionLabel: title
    property color tint: "#1385ff"
    property bool active
    property bool available: true
    property bool separateSettings: true
    property bool expanded: false
    signal toggled()
    signal settings()
    implicitHeight: 49
    implicitWidth: 184
    T.Button {
        id: action
        anchors.left: parent.left
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        anchors.right: more.left
        anchors.leftMargin: 4
        hoverEnabled: true
        Accessible.name: row.actionLabel + ", " + row.detail
        onClicked: row.available ? row.toggled() : row.settings()
        background: Rectangle {
            color: action.down ? "#36ffffff" : action.hovered ? "#18ffffff" : "transparent"
            radius: 13
            border.color: action.visualFocus ? "#a7d1ff" : "transparent"
        }
        contentItem: Item {
            Rectangle {
                id: chip
                anchors.left: parent.left
                anchors.leftMargin: 6
                anchors.verticalCenter: parent.verticalCenter
                width: 34
                height: 34
                radius: 17
                color: row.active ? row.tint : "#2affffff"
                border.color: "#20ffffff"
                Behavior on color { ColorAnimation { duration: 125 } }
                Mark {
                    anchors.centerIn: parent
                    glyph: row.glyph
                    ink: row.active ? "#ffffff" : glass.secondary
                    opacity: row.available ? 1 : 0.8
                }
            }
            Column {
                anchors.left: chip.right
                anchors.leftMargin: 9
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                spacing: 1
                Text {
                    width: parent.width
                    text: row.title
                    color: glass.primary
                    font.pixelSize: 14
                    font.weight: Font.DemiBold
                    textFormat: Text.PlainText
                    elide: Text.ElideRight
                }
                Text {
                    width: parent.width
                    text: row.detail
                    color: glass.secondary
                    font.pixelSize: 12
                    textFormat: Text.PlainText
                    elide: Text.ElideRight
                }
            }
        }
    }
    IconButton {
        id: more
        anchors.right: parent.right
        anchors.rightMargin: 4
        anchors.verticalCenter: parent.verticalCenter
        width: visible ? 26 : 0
        visible: row.separateSettings
        glyph: "chevron"
        glyphSize: 13
        ink: glass.secondary
        text: row.title + " options"
        objectName: "options-" + row.title
        rotation: row.expanded ? 90 : 0
        onClicked: row.settings()
    }
}
