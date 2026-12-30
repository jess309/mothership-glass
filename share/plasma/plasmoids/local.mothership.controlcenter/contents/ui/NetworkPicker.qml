// SPDX-License-Identifier: GPL-3.0-only
pragma ComponentBehavior: Bound
import QtQuick
import org.kde.plasma.networkmanagement as Network

QuickMenu {
    id: menu
    required property var connections
    required property var handler
    required property bool wireless
    required property bool powered
    signal settings()
    title: wireless ? (powered ? "Wi-Fi networks" : "Wi-Fi is off")
                    : (powered ? "Saved connections and VPNs" : "Networking is off")

    Repeater {
        model: menu.visible && menu.powered ? menu.connections : null
        delegate: MenuChoice {
            id: entry
            required property var model
            readonly property bool wifi: model.Type === Network.Enums.Wireless
            readonly property bool saved: !!model.Uuid
            readonly property bool pending: model.ConnectionState === Network.Enums.Activating
                                           || model.ConnectionState === Network.Enums.Deactivating
            visible: menu.wireless ? wifi : saved
            enabled: !pending && (selected || model.ConnectionState === Network.Enums.Deactivated)
            selected: model.ConnectionState === Network.Enums.Activated
            text: (model.ItemUniqueName || model.Name || model.Ssid || "Connection")
                  + (wifi && model.Signal > 0 ? "  ·  " + model.Signal + "%" : "")
                  + (pending ? "  ·  Updating…" : selected ? "  ·  Disconnect" : "")
            onClicked: {
                if (selected) menu.handler.deactivateConnection(model.ConnectionPath, model.DevicePath)
                else if (saved) menu.handler.activateConnection(model.ConnectionPath, model.DevicePath, model.SpecificPath)
                // Plasma's network agent owns new credentials and authentication.
                else if (wifi) menu.handler.addAndActivateConnection(model.DevicePath, model.SpecificPath)
            }
        }
    }
    MenuChoice {
        visible: menu.wireless && menu.powered
        text: "Scan for networks"
        Accessible.role: Accessible.Button
        onClicked: menu.handler.requestScan()
    }
    MenuChoice {
        text: "Network Settings…"
        Accessible.role: Accessible.Button
        onClicked: menu.settings()
    }
}
