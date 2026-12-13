// SPDX-License-Identifier: GPL-3.0-only
import QtQuick
import QtQuick.Templates as T
import QtQuick.Controls as QQC
import org.kde.kirigami as Kirigami

T.Button {
    id: tile
    GlassPalette { id: glass }
    property var image
    property string caption: text
    property bool attention: false
    property bool app: false
    signal menuRequested()
    signal secondaryRequested()
    property bool showLabel: true
    height: showLabel ? (app ? 56 : 52) : 40
    hoverEnabled: true
    focusPolicy: Qt.StrongFocus
    Accessible.name: text
    QQC.ToolTip.visible: (hovered || visualFocus) && text.length > 0
    QQC.ToolTip.text: text.replace(/<[^>]*>/g, "")
    QQC.ToolTip.delay: 450
    Keys.onMenuPressed: menuRequested()
    Keys.onPressed: event => {
        if (event.key === Qt.Key_F10 && (event.modifiers & Qt.ShiftModifier)) {
            menuRequested()
            event.accepted = true
        }
    }
    TapHandler {
        acceptedButtons: Qt.RightButton | Qt.MiddleButton
        onTapped: (eventPoint, button) => {
            if (button === Qt.RightButton) tile.menuRequested()
            else tile.secondaryRequested()
        }
    }
    background: Rectangle {
        radius: 12
        color: tile.down ? "#44ffffff" : tile.hovered || tile.visualFocus ? "#26ffffff" : "transparent"
        border.color: tile.visualFocus ? "#96c9ff" : "transparent"
    }
    contentItem: Item {
        Kirigami.Icon {
            id: glyph
            anchors.horizontalCenter: parent.horizontalCenter
            y: tile.showLabel ? 6 : (parent.height - height) / 2
            width: tile.app ? 26 : 22
            height: width
            source: tile.image
            color: glass.primary
            fallback: tile.app ? "application-x-executable" : "preferences-system"
            animated: false
        }
        Rectangle {
            anchors.right: glyph.right
            anchors.top: glyph.top
            anchors.margins: -3
            width: 9
            height: 9
            radius: 5
            color: "#ff594e"
            border.color: "#522934"
            visible: tile.attention
        }
        Text {
            width: parent.width - 2
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: glyph.bottom
            anchors.topMargin: 4
            horizontalAlignment: Text.AlignHCenter
            visible: tile.showLabel
            text: tile.caption
            textFormat: Text.PlainText
            font.pixelSize: 11
            color: tile.app ? glass.primary : glass.secondary
            elide: Text.ElideRight
        }
    }
}
