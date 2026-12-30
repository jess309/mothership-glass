// SPDX-License-Identifier: GPL-3.0-only
import QtQuick
import QtQuick.Templates as T

Surface {
    id: level
    GlassPalette { id: glass }
    property string title
    property string glyph
    property string actionLabel: title
    property string hint
    property bool expanded: false
    property bool hasOptions: true
    property bool available: true
    property real fraction: 0
    signal moved(real amount)
    signal iconClicked()
    signal settings()
    implicitHeight: available ? 80 : 52
    implicitWidth: 370

    IconButton {
        id: speaker
        x: 5
        y: level.available ? 4 : 9
        glyph: level.glyph
        text: level.actionLabel
        glyphSize: 19
        onClicked: level.iconClicked()
    }
    T.Button {
        id: heading
        enabled: level.hasOptions
        objectName: "options-" + level.title
        anchors.left: speaker.right
        anchors.right: parent.right
        anchors.rightMargin: 7
        height: 32
        anchors.verticalCenter: speaker.verticalCenter
        hoverEnabled: true
        Accessible.name: level.title + ", " + level.hint
        onClicked: level.settings()
        background: Rectangle {
            radius: 9
            color: heading.hovered || heading.visualFocus ? "#1cffffff" : "transparent"
            border.color: heading.visualFocus ? "#95caff" : "transparent"
        }
        contentItem: Item {
            Text {
                id: titleText
                anchors.left: parent.left
                anchors.verticalCenter: parent.verticalCenter
                text: level.title
                width: Math.min(implicitWidth, parent.width * 0.53)
                elide: Text.ElideRight
                textFormat: Text.PlainText
                color: glass.primary
                font.pixelSize: 14
                font.weight: Font.DemiBold
            }
            Text {
                anchors.left: titleText.right
                anchors.leftMargin: 9
                anchors.right: arrow.left
                anchors.rightMargin: 6
                anchors.verticalCenter: parent.verticalCenter
                text: level.hint
                textFormat: Text.PlainText
                color: glass.secondary
                elide: Text.ElideRight
                horizontalAlignment: Text.AlignRight
                font.pixelSize: 12
            }
            Mark {
                id: arrow
                visible: level.hasOptions
                width: 13
                height: width
                anchors.right: parent.right
                anchors.rightMargin: 6
                anchors.verticalCenter: parent.verticalCenter
                glyph: "chevron"
                rotation: level.expanded ? 90 : 0
                ink: glass.secondary
            }
        }
    }
    T.Slider {
        id: slider
        visible: level.available
        enabled: visible
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 10
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.leftMargin: 13
        anchors.rightMargin: 13
        height: 31
        padding: 0
        from: 0
        to: 100
        stepSize: 1
        live: true
        Accessible.name: level.title
        wheelEnabled: true
        onMoved: level.moved(value / 100)
        Binding {
            target: slider
            property: "value"
            when: !slider.pressed
            value: Math.max(0, Math.min(100, level.fraction * 100))
            restoreMode: Binding.RestoreNone
        }
        background: Rectangle {
            anchors.fill: parent
            radius: height / 2
            color: "#6009101b"
            border.width: 1
            border.color: slider.visualFocus ? "#81c4ff" : "#24ffffff"
            Rectangle {
                x: 1
                y: 1
                height: parent.height - 2
                width: height + (parent.width - height - 2) * slider.visualPosition
                radius: height / 2
                gradient: Gradient {
                    GradientStop { position: 0; color: "#ffffff" }
                    GradientStop { position: 1; color: "#dbe7f2" }
                }
            }
            Mark {
                x: 7
                anchors.verticalCenter: parent.verticalCenter
                glyph: level.glyph
                width: 17
                height: 17
                ink: "#53617a"
            }
        }
        handle: Item {
            width: 30
            height: 30
            x: slider.visualPosition * (slider.width - width)
            Rectangle {
                anchors.fill: parent
                anchors.margins: 1
                radius: 14
                color: "#fdfeff"
                border.color: "#b3c3db"
                opacity: slider.pressed && slider.position > 0.07 ? 1 : 0
                Behavior on opacity { NumberAnimation { duration: 90 } }
            }
        }
    }
}
