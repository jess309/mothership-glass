// SPDX-License-Identifier: GPL-3.0-only
import QtQuick
import QtTest
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as Plasma
import "../share/plasma/plasmoids/local.mothership.clearbar/contents/ui" as Bar

Item {
    width: 300
    height: 90
    Item {
        id: panel
        Plasma.Label { id: clock; text: "9:41" }
        Plasma.ToolButton { id: menu; x: 80; text: "Files" }
    }
    Plasma.Label { id: popup; y: 54; text: "Control Center" }
    Bar.ClearPanelText { id: contrast; panel: panel; active: false }
    TestCase {
        name: "ClearPanel"
        when: windowShown
        function test_palette() {
            const original = clock.color.toString()
            const inherited = panel.Kirigami.Theme.inherit
            verify(clock.color.hslLightness < 0.4)
            for (let detach of [false, true]) {
                contrast.active = true
                tryVerify(() => clock.color.hslLightness > 0.9)
                tryCompare(menu.Kirigami.Theme, "textColor", clock.color)
                compare(popup.color.toString(), original)
                if (detach) contrast.panel = null
                else contrast.active = false
                tryCompare(clock, "color", original)
                compare(panel.Kirigami.Theme.inherit, inherited)
            }
        }
    }
}
