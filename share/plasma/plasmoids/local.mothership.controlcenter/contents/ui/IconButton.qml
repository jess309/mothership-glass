// SPDX-License-Identifier: GPL-3.0-only
import QtQuick
import QtQuick.Templates as T
import QtQuick.Controls as QQC

T.Button {
    id: button
    GlassPalette { id: glass }
    property string glyph
    property color ink: glass.primary
    property int glyphSize: 19
    property color base: "transparent"
    implicitWidth: 34
    implicitHeight: 34
    hoverEnabled: true
    opacity: enabled ? 1 : 0.44
    Accessible.name: text
    QQC.ToolTip.visible: hovered && text.length > 0
    QQC.ToolTip.text: text
    QQC.ToolTip.delay: 600
    background: Rectangle {
        radius: Math.min(width, height)/2
        color: button.down ? "#4affffff" : button.hovered ? "#2cffffff" : button.base
        border.color: button.visualFocus ? "#96c9ff" : "transparent"
        border.width: 2
    }
    contentItem: Item {
        Mark {
            width: button.glyphSize
            height: width
            anchors.centerIn: parent
            glyph: button.glyph
            ink: button.ink
        }
    }
}
