// SPDX-License-Identifier: GPL-3.0-only
import QtQuick
import QtTest
import "../share/plasma/plasmoids/local.mothership.controlcenter/contents/ui" as Center

Item {
    width: 380; height: 240
    QtObject {
        id: local
        property string name: "internal"
        property string description: "Audio"
        property var ports: [{description: "Speakers", availability: 1},
                             {description: "Disconnected", availability: 2},
                             {description: "Headphones", availability: 1}]
        property int activePortIndex: 0
    }
    QtObject {
        id: network
        property string name: "raop"
        property string description: "AirPlay"
        property var ports: []
        property int switches: 0
        function switchStreams() { ++switches }
    }
    ListModel { id: devices; dynamicRoles: true }
    Center.OutputPicker {
        id: picker
        width: parent.width
        current: local
        devices: devices
        unavailable: 2
    }
    TestCase {
        name: "OutputPicker"
        when: windowShown
        function test_ports_and_network() {
            devices.append({PulseObject: local})
            // JS models can use the same reserved role as Plasma's sink.
            const device = {name: network.name, description: network.description,
                            ports: [], "default": false, switchStreams: () => ++network.switches}
            devices.append({PulseObject: device})
            wait(50)
            const group = picker.childAt(25, 20).childAt(12, 10)
            const speakers = group.childAt(12, 10)
            verify(speakers.selected)
            compare(local.activePortIndex, 0)
            mouseClick(picker, 40, 60)
            compare(local.activePortIndex, 2)
            verify(!speakers.selected)
            verify(group.childAt(12, 52).selected)
            mouseClick(picker, 40, 98)
            compare(network.switches, 1)
            devices.remove(1)
            tryCompare(picker, "height", 120)
        }
    }
}
