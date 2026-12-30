// SPDX-License-Identifier: GPL-3.0-only
import QtQuick
import QtCore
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
    Component { id: layoutCopy; Center.ControlEditor { width: 380; visible: false } }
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
        function test_wake() {
            if (!String(StandardPaths.writableLocation(StandardPaths.GenericConfigLocation)).endsWith("/focus-sandbox"))
                skip("Use the isolated helper in test_stacks.py")
            const tile = findChild(panel, "wakeTile")
            verify(tile.visible)
            tryCompare(tile, "detail", "Off")
            mouseClick(tile, 28, tile.height / 2)
            tryCompare(tile, "detail", "Listening")
            verify(tile.active)
            panel.popupOpen = false
            panel.popupOpen = true
            tryCompare(tile, "detail", "Listening")
            mouseClick(tile, 28, tile.height / 2)
            tryCompare(tile, "detail", "Off")
            verify(!tile.active)
        }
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
        function test_layout() {
            const button = findChild(panel, "editControls")
            const editor = findChild(panel, "controlEditor")
            const initial = panel.wifi
            mouseClick(button)
            waitForRendering(panel)
            const toggle = findChild(editor, "visibility-wifi")
            mouseClick(toggle)
            verify(!editor.shown.includes("wifi"))
            const move = findChild(editor, "move-focus")
            const start = move.mapToItem(panel, 50, 15)
            mousePress(panel, start.x, start.y)
            mouseMove(panel, start.x, start.y - 132)
            compare(editor.shown[0], "focus")
            mouseRelease(panel, start.x, start.y - 132)
            mouseClick(button)
            waitForRendering(panel)
            compare(panel.wifi, initial)
            verify(!findChild(panel, "options-Wi-Fi").visible)
            const top = findChild(panel, "options-Focus").mapToItem(panel, 0, 0)
            verify(top.y < 90 && top.x < panel.width / 2)
            panel.popupOpen = false
            panel.popupOpen = true
            tryVerify(() => {
                const loaded = layoutCopy.createObject(parent)
                const match = loaded.shown[0] === "focus" && !loaded.shown.includes("wifi")
                loaded.destroy()
                return match
            })
            mouseClick(button)
            waitForRendering(panel)
            mouseClick(toggle)
            verify(editor.shown.includes("wifi"))
            editor.reset()
            compare(editor.shown, editor.keys)
            mouseClick(button)
            waitForRendering(panel)
            verify(findChild(panel, "options-Wi-Fi").visible)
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
