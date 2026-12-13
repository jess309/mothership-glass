// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import "bridge" as Local

Item {
    id: host
    Local.OverviewBridge {
        id: bridge
        onFoundStrip: (scene, bar, repeater) => {
            controller.createObject(host, {scene, bar, repeater, bridge})
        }
    }
    Component {
        id: controller
        Strip {}
    }
}
