// SPDX-License-Identifier: GPL-3.0-only
pragma ComponentBehavior: Bound
import QtQuick

Surface {
    id: picker
    required property var devices
    required property var current
    required property int unavailable
    property bool input: false
    signal settings()
    implicitHeight: choices.implicitHeight + 12

    Column {
        id: choices
        x: 6; y: 6
        width: parent.width - 12
        MenuChoice {
            visible: !picker.current
            enabled: false
            text: picker.input ? "No microphone selected" : "No output selected"
            Accessible.role: Accessible.StaticText
        }
        Repeater {
            model: picker.devices
            delegate: Column {
                id: output
                required property var model
                readonly property var sink: model.PulseObject
                readonly property var ports: sink?.ports ?? []
                width: choices.width
                visible: !!sink && sink.name !== "auto_null" && (!picker.input || !sink.name.endsWith(".monitor"))
                // Headphones and speakers may be ports of the same card.
                // Network outputs commonly have no ports at all.
                Repeater {
                    model: Math.max(1, output.ports.length)
                    delegate: MenuChoice {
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
        MenuChoice {
            text: "Audio Settings…"
            Accessible.role: Accessible.Button
            onClicked: picker.settings()
        }
    }
}
