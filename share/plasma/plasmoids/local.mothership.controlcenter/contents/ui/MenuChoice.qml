// SPDX-License-Identifier: GPL-3.0-only
import QtQuick
import QtQuick.Templates as T

T.Button {
    GlassPalette { id: glass }
    id: choice
    property bool selected: false
    width: parent.width
    height: 36
    opacity: enabled ? 1 : 0.65
    hoverEnabled: true
    focusPolicy: Qt.StrongFocus
    Accessible.name: text
    Accessible.checked: selected
    Accessible.role: Accessible.RadioButton
    background: Rectangle {
        radius: 10
        color: choice.hovered || choice.visualFocus ? glass.hover : "transparent"
        border.color: choice.visualFocus ? glass.primary : "transparent"
    }
    contentItem: Text {
        leftPadding: 10
        rightPadding: 10
        verticalAlignment: Text.AlignVCenter
        textFormat: Text.PlainText
        elide: Text.ElideRight
        text: (choice.selected ? "✓  " : "     ") + choice.text
        color: glass.primary
        font.pixelSize: 13
        font.weight: choice.selected ? Font.DemiBold : Font.Normal
    }
}
