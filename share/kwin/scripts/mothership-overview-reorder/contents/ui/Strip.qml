// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import org.kde.kwin as KWin
import org.kde.kirigami as Kirigami

Item {
    id: strip
    required property Item scene
    required property Item bar
    required property Item repeater
    required property QtObject bridge
    readonly property bool available: !!scene && !!bar && !!repeater
        && scene.overviewVal > 0.98 && scene.gridVal < 0.02 && repeater.count > 1
    readonly property bool vertical: bar?.verticalDesktopBar ?? false
    readonly property Item grid: repeater?.parent ?? null
    property var thumbnails: []
    property Item moving: null
    property Item destination: null
    property point pointer
    property point grab
    readonly property real gap: grid ? grid.spacing : 0
    onAvailableChanged: if (!available) cancel()

    // Find only the original thumbnail's click area. Label editing, delete,
    // add, window drops, and Grid View keep their normal event handlers.
    function rebuild() {
        cancel()
        const items = []
        if (repeater) {
            for (let i = 0; i < repeater.count; ++i) {
                const card = repeater.itemAt(i)
                if (!card || !card.desktop) continue
                for (const part of card.children) {
                    if (!part.children.some(child => child instanceof DropArea)) continue
                    const area = part.children.find(child => child instanceof MouseArea)
                    if (area) items.push({card, area})
                    break
                }
            }
        }
        thumbnails = items
        if (repeater?.count && items.length !== repeater.count)
            console.warn("Mothership Overview Reorder could not match all thumbnails")
    }

    Component.onCompleted: rebuild()
    Connections {
        target: strip.repeater
        function onItemAdded() { Qt.callLater(strip.rebuild) }
        function onItemRemoved() { Qt.callLater(strip.rebuild) }
    }
    onSceneChanged: if (!scene) destroy()

    function cancel() {
        moving = null
        destination = null
    }
    function begin(card, press) {
        if (!available || !grid) return
        const start = grid.mapFromItem(null, press)
        grab = Qt.point(start.x - card.x, start.y - card.y)
        pointer = start
        moving = card
        destination = card
    }
    function update(pos) {
        if (!moving || !grid || !available) return
        pointer = grid.mapFromItem(null, pos)
        // Use the original layout coordinates. Transforms only affect the preview.
        for (const entry of thumbnails) {
            const c = entry.card
            if (!c) continue
            const margin = gap / 2
            if (pointer.x >= c.x - margin && pointer.x < c.x + c.width + margin
                    && pointer.y >= c.y - margin && pointer.y < c.y + c.height + margin) {
                destination = c
                return
            }
        }
        destination = null
    }
    function finish(pos) {
        update(pos)
        const from = moving?.desktop
        const to = destination?.desktop
        cancel()
        if (!available || !from || !to || from === to) return
        // Let Qt finish the pointer release before KWin updates both repeaters.
        Qt.callLater(() => {
            if (!available || !from || !to) return
            const desks = KWin.Workspace.desktops
            const index = desks.indexOf(to)
            if (index >= 0 && desks.indexOf(from) >= 0)
                KWin.Workspace.moveDesktop(from, index)
        })
    }

    function displacement(card, horizontal) {
        if (!moving || !card || horizontal === vertical) return 0
        const axis = horizontal ? "x" : "y"
        if (!destination) return 0
        if (card === moving) {
            // Limit the preview to the row/column of actual desktop slots.
            const first = repeater.itemAt(0)
            const last = repeater.itemAt(repeater.count - 1)
            if (!first || !last) return 0
            const a = first[axis], b = last[axis]
            return Math.min(Math.max(a,b), Math.max(Math.min(a,b), pointer[axis] - grab[axis])) - card[axis]
        }
        const src = moving.index, dst = destination.index, i = card.index
        const next = src < i && i <= dst ? i - 1 : dst <= i && i < src ? i + 1 : i
        return next !== i ? (repeater.itemAt(next)?.[axis] ?? card[axis]) - card[axis] : 0
    }

    Instantiator {
        model: strip.thumbnails
        delegate: Item {
            id: handle
            required property var modelData
            readonly property Item card: modelData.card ?? null
            readonly property bool lifted: !!card && strip.moving === card
            parent: modelData.area ?? null
            anchors.fill: parent
            enabled: strip.available && !!card
            Component.onCompleted: strip.bridge.attachOffset(card, offset)

            Translate {
                id: offset
                x: strip.displacement(handle.card, true)
                y: strip.displacement(handle.card, false)
                Behavior on x {
                    enabled: !!strip.moving && !handle.lifted && Kirigami.Units.longDuration > 0
                    NumberAnimation { duration: 125; easing.type: Easing.OutCubic }
                }
                Behavior on y {
                    enabled: !!strip.moving && !handle.lifted && Kirigami.Units.longDuration > 0
                    NumberAnimation { duration: 125; easing.type: Easing.OutCubic }
                }
            }
            Binding { target: handle.card; property: "z"; value: 10; when: handle.lifted }
            Binding { target: handle.card; property: "opacity"; value: 0.86; when: handle.lifted }
            Rectangle {
                anchors.fill: parent
                anchors.margins: -2
                color: "transparent"
                border.width: 3
                border.color: Kirigami.Theme.highlightColor
                radius: Kirigami.Units.cornerRadius
                visible: handle.lifted
            }
            DragHandler {
                // Share the native MouseArea so a click still activates its desktop.
                id: drag
                parent: handle.parent
                enabled: handle.enabled
                target: null
                acceptedButtons: Qt.LeftButton
                cursorShape: active ? Qt.ClosedHandCursor : Qt.OpenHandCursor
                onGrabChanged: (transition, point) => {
                    if (transition === PointerDevice.GrabExclusive) {
                        strip.begin(handle.card, point.scenePressPosition)
                        strip.update(point.scenePosition)
                    } else if (handle.lifted && transition === PointerDevice.UngrabExclusive) {
                        strip.finish(point.scenePosition)
                    } else if (handle.lifted && transition === PointerDevice.CancelGrabExclusive) {
                        strip.cancel()
                    }
                }
                onCentroidChanged: if (active && handle.lifted) strip.update(centroid.scenePosition)
            }
        }
    }
}
