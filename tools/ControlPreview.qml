// SPDX-License-Identifier: GPL-3.0-only
// Use the real UI components with fixed values. No network, audio or tray models.
import QtQuick
import "controls"

Column {
    id: panel
    property int volume: 52
    width: 396
    height: 556
    spacing: 10
    GlassPalette { id: demoColors }
    Item {
        width: parent.width
        height: 37
        Text {
            x: 5
            anchors.verticalCenter: parent.verticalCenter
            text: "Control Center"
            color: demoColors.primary
            font.pixelSize: 19
            font.weight: Font.DemiBold
        }
        IconButton { anchors.right: parent.right; glyph: "settings"; base: "#1dffffff" }
    }
    Row {
        spacing: 10
        Surface {
            width: 199; height: 165
            Column {
                x: 6; y: 6
                SwitchRow { width: 187; height: 51; title: "Wi-Fi"; glyph: "wifi"; detail: "On"; active: true }
                SwitchRow { width: 187; height: 51; title: "Bluetooth"; glyph: "bluetooth"; detail: "2 connected"; active: true }
                SwitchRow { width: 187; height: 51; title: "Network"; glyph: "network"; detail: "Aurora"; active: true; tint: "#13ae82" }
            }
        }
        Column {
            spacing: 9
            Surface {
                width: 187; height: 78
                SwitchRow { anchors.fill: parent; anchors.margins: 6; title: "Focus"; glyph: "focus"; detail: "Until 10:30"; active: true; tint: "#8961e9" }
            }
            Surface {
                width: 187; height: 78
                SwitchRow { anchors.fill: parent; anchors.margins: 6; title: "Microphone"; glyph: "micOff"; detail: "Muted"; active: true; tint: "#df574f" }
            }
        }
    }
    Level { width: parent.width; glyph: "sun"; title: "Display"; hint: "78%"; fraction: .78 }
    Level { width: parent.width; glyph: "volume"; title: "Sound"; hint: "Speakers  ·  " + panel.volume + "%"; fraction: panel.volume / 100 }
    Surface {
        width: parent.width; height: 76
        Rectangle {
            x: 13; y: 13; width: 50; height: 50; radius: 9
            gradient: Gradient {
                GradientStop { position: 0; color: "#3538aa" }
                GradientStop { position: 0.57; color: "#e478bc" }
                GradientStop { position: 1; color: "#ffb062" }
            }
            Mark { anchors.centerIn: parent; glyph: "music"; width: 26; height: 26 }
        }
        Column {
            x: 76; anchors.verticalCenter: parent.verticalCenter; spacing: 2
            Text { text: "Afterglow"; color: demoColors.primary; font.pixelSize: 14; font.weight: Font.DemiBold }
            Text { text: "Pacific Orbit"; color: demoColors.secondary; font.pixelSize: 12 }
        }
        Row {
            anchors.right: parent.right; anchors.rightMargin: 9; anchors.verticalCenter: parent.verticalCenter
            IconButton { glyph: "previous" }
            IconButton { glyph: "pause"; glyphSize: 23 }
            IconButton { glyph: "next" }
        }
    }
    Surface {
        width: parent.width; height: 68
        Row {
            x: 9; y: 8
            Repeater {
                model: ["Audio", "Displays", "Focus", "Network", "Light", "Music"]
                delegate: Column {
                    required property int index
                    required property string modelData
                    width: 63; spacing: 4; topPadding: 6
                    Mark {
                        anchors.horizontalCenter: parent.horizontalCenter
                        glyph: ["volume","network","focus","wifi","sun","music"][index]
                        ink: demoColors.primary
                    }
                    Text { anchors.horizontalCenter: parent.horizontalCenter; text: modelData; font.pixelSize: 11; color: demoColors.secondary }
                }
            }
        }
    }
}
