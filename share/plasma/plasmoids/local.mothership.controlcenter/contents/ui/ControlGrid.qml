// SPDX-License-Identifier: GPL-3.0-only
import QtQuick

Item {
    id: grid
    required property var order
    required property var controls
    required property var menus
    required property string expanded
    readonly property int gap: 10
    readonly property var small: ["wifi", "bluetooth", "network", "focus", "mic", "wake"]
    readonly property var rows: {
        const result = []
        const keys = order.filter(k => !!controls[k])
        while (keys.length) {
            const key = keys.shift()
            const row = [key]
            if (small.includes(key) && small.includes(keys[0])) row.push(keys.shift())
            result.push(row)
            if (row.includes(expanded) && menus[expanded]) result.push(["menu"])
        }
        return result
    }
    function item(key) { return key === "menu" ? menus[expanded] : controls[key] }
    // Geometry depends only on available width, visibility, order and measured
    // heights. Neither hiding nor moving a control recreates its live service.
    function arrange() {
        for (const key of Object.keys(controls)) {
            if (controls[key]) controls[key].visible = order.includes(key)
        }
        let top = 0
        for (const row of rows) {
            const cellWidth = (width - (row.length - 1) * gap) / row.length
            let tallest = 0
            for (let i = 0; i < row.length; ++i) {
                const child = item(row[i])
                child.width = cellWidth
                child.x = i * (cellWidth + gap)
                child.y = top
                tallest = Math.max(tallest, child.height)
            }
            top += tallest + gap
        }
        height = Math.max(0, top - gap)
    }
    onRowsChanged: Qt.callLater(arrange)
    onWidthChanged: Qt.callLater(arrange)
    Instantiator {
        model: grid.children
        delegate: Connections {
            required property var modelData
            target: modelData
            function onHeightChanged() { Qt.callLater(grid.arrange) }
        }
    }
    Component.onCompleted: arrange()
}
