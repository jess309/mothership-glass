// SPDX-License-Identifier: GPL-3.0-only
pragma ComponentBehavior: Bound
import QtQuick

QuickMenu {
    id: menu
    required property var devices
    required property bool powered
    signal settings()
    title: !powered ? "Bluetooth is off" : devices.length ? "Paired devices" : "No paired devices"
    property var confirming: null
    onVisibleChanged: confirming = null
    onPoweredChanged: confirming = null
    Repeater {
        model: menu.powered ? menu.devices : []
        delegate: MenuChoice {
            required property var modelData
            selected: modelData.connected
            text: (modelData.friendlyName || modelData.name) + (!selected ? "" :
                  menu.confirming === modelData ? "  ·  Confirm disconnect" : "  ·  Disconnect")
            onClicked: {
                if (selected && menu.confirming !== modelData) {
                    menu.confirming = modelData
                    return
                }
                menu.confirming = null
                if (selected) modelData.disconnectFromDevice()
                else modelData.connectToDevice()
            }
        }
    }
    MenuChoice {
        text: "Bluetooth Settings…"
        Accessible.role: Accessible.Button
        onClicked: menu.settings()
    }
}
