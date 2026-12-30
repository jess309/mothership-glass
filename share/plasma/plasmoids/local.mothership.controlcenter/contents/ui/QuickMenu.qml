// SPDX-License-Identifier: GPL-3.0-only
import QtQuick

Surface {
    id: menu
    required property string title
    default property alias options: list.data
    implicitHeight: list.implicitHeight + 12
    GlassPalette { id: glass }
    Column {
        id: list
        x: 6; y: 6
        width: parent.width - 12
        Text {
            width: parent.width
            leftPadding: 10
            height: 30
            verticalAlignment: Text.AlignVCenter
            font.pixelSize: 13
            font.weight: Font.DemiBold
            color: glass.secondary
            text: menu.title
            textFormat: Text.PlainText
            elide: Text.ElideRight
        }
    }
}
