// SPDX-License-Identifier: GPL-3.0-only
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Templates as T

Surface {
    id: picker
    required property var devices
    required property var current
    required property int unavailable
    signal settings()
    GlassPalette { id: glass }
    implicitHeight: choices.implicitHeight + 12

    component Choice: T.Button {
        id: choice
        property bool selected: false
        width: choices.width
        height: 36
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
    Column {
        id: choices
        x: 6; y: 6
        width: parent.width - 12
        Repeater {
            model: picker.devices
            delegate: Column {
                id: output
                required property var model
                readonly property var sink: model.PulseObject
                readonly property var ports: sink?.ports ?? []
                width: choices.width
                visible: !!sink && sink.name !== "auto_null"
                // Headphones and speakers may be ports of the same card.
                // Network outputs commonly have no ports at all.
                Repeater {
                    model: Math.max(1, output.ports.length)
                    delegate: Choice {
                        required property int index
                        readonly property var port: output.ports[index] ?? null
                        readonly property var device: output.sink
                        visible: !port || port.availability !== picker.unavailable
                        selected: !!device && picker.current === device
                                  && (!port || device.activePortIndex === index)
                        text: (port && output.ports.length > 1 ? port.description + " · " : "")
                              + (device?.description || device?.name || "")
                        onClicked: {
                            if (!device || selected) return
                            if (port) device.activePortIndex = index
                            if (device !== picker.current) {
                                device.default = true
                                device.switchStreams()
                            }
                        }
                    }
                }
            }
        }
        Choice {
            text: "Audio Settings…"
            Accessible.role: Accessible.Button
            onClicked: picker.settings()
        }
    }
}
