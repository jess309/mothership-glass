// SPDX-License-Identifier: GPL-3.0-only
import QtQuick
import QtTest
import org.kde.plasma.networkmanagement as Network
import "../share/plasma/plasmoids/local.mothership.controlcenter/contents/ui" as Center

Item {
    width: 800; height: 940
    Center.FocusController { id: modes; automatic: false }
    Center.ControlPanel {
        id: panel
        width: 380; height: 930
        focusModes: modes
        tray: QtObject { property var systemTrayModel: [] }
    }
    SignalSpy { id: dismissed; target: panel; signalName: "dismiss" }

    QtObject {
        id: handler
        property var request: []
        function activateConnection(path, device, specific) { request = [path, device, specific] }
        function addAndActivateConnection(device, specific) { request = [device, specific] }
        function deactivateConnection(path, device) { request = [path, device] }
    }
    ListModel { id: profiles; dynamicRoles: true }
    Center.NetworkPicker {
        id: networks
        x: 400; width: 375
        handler: handler
        connections: profiles
        powered: true
        wireless: true
    }
    QtObject {
        id: headphones
        property string friendlyName: "Headphones"
        property bool connected: false
        function connectToDevice() { connected = true }
        function disconnectFromDevice() { connected = false }
    }
    Center.BluetoothPicker {
        id: bluetooth
        x: 400; y: 250; width: 375
        devices: [headphones]
        powered: true
    }
    Center.DisplayPicker {
        id: monitor
        x: 400; y: 430; width: 375
        available: true
        fraction: 0.5
        onMoved: amount => fraction = amount
    }
    Center.Level {
        id: level
        x: 400; y: 820; width: 375
        fraction: 0.25
        property int clicks: 0
        onMoved: amount => fraction = amount
        onIconClicked: ++clicks
    }
    TestCase {
        name: "Menus"
        when: windowShown
        function test_arrows() {
            const arrows = [["Wi-Fi", "wifi"], ["Bluetooth", "bluetooth"], ["Network", "network"],
                            ["Focus", "focus"], ["Microphone", "mic"], ["Display", "display-"],
                            ["Sound", "sound"], ["System Tray", "tray"]]
            for (const [name, menu] of arrows) {
                const arrow = findChild(panel, "options-" + name)
                verify(!!arrow && arrow.visible, name)
                mouseClick(arrow, arrow.width - 8, arrow.height / 2)
                compare(panel.openMenu, menu)
                waitForRendering(panel)
                if (menu === "focus") keyClick(Qt.Key_Escape)
                else mouseClick(arrow)
                compare(panel.openMenu, "")
                waitForRendering(panel)
            }
            compare(dismissed.count, 0)
            verify(!modes.active)
        }
        function test_device() {
            mouseClick(bluetooth, 60, 56)
            verify(headphones.connected)
            mouseClick(bluetooth, 60, 56)
            verify(headphones.connected)
            bluetooth.visible = false
            bluetooth.visible = true
            mouseClick(bluetooth, 60, 56)
            verify(headphones.connected)
            mouseClick(bluetooth, 60, 56)
            verify(!headphones.connected)
        }
        function test_display_and_slider() {
            mouseClick(monitor, 60, 128)
            compare(monitor.fraction, 0.75)
            mouseClick(level, 22, 22)
            compare(level.clicks, 1)
            mouseClick(level, 288, 55)
            verify(level.fraction > 0.6)
            compare(level.clicks, 1)
        }
        function test_wireless_and_vpn() {
            profiles.append({Type: Network.Enums.Wireless, Name: "Home", ConnectionPath: "home",
                ConnectionState: Network.Enums.Activated, Uuid: "saved", DevicePath: "radio", SpecificPath: "ap"})
            profiles.append({Type: Network.Enums.Wireless, Name: "Guest", ConnectionPath: "",
                ConnectionState: Network.Enums.Deactivated, Uuid: "", DevicePath: "radio", SpecificPath: "guest"})
            profiles.append({Type: Network.Enums.Vpn, Name: "Office", ConnectionPath: "vpn",
                ConnectionState: Network.Enums.Deactivated, Uuid: "saved2", DevicePath: "nic", SpecificPath: "office"})
            waitForRendering(networks)
            compare(handler.request, [])
            mouseClick(networks, 60, 54)
            compare(handler.request, ["home", "radio"])
            mouseClick(networks, 60, 90)
            compare(handler.request, ["radio", "guest"])
            networks.wireless = false
            waitForRendering(networks)
            mouseClick(networks, 60, 90)
            compare(handler.request, ["vpn", "nic", "office"])
        }
    }
}
