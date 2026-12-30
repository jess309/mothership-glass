// SPDX-License-Identifier: GPL-3.0-only
pragma ComponentBehavior: Bound
import QtQuick
import QtCore
import QtQuick.Effects
import QtQml.Models
import org.kde.taskmanager as Tasks
import org.kde.kirigami as Kirigami
import org.kde.plasma.core as PlasmaCore

Item {
    id: contours
    property var icons
    property bool hoverEffects: true
    property bool wave: false
    HoverHandler {
        id: pointer
        parent: contours.panel
        enabled: contours.wave && contours.hoverEffects && !!parent
        blocking: false
    }
    // Measure in the unscaled panel slots. The cosine reaches zero with
    // a flat slope at a distance of two icons on either side of the pointer.
    function magnification(slot, hovered) {
        if (!wave || !slot || !pointer.hovered || !slot.width)
            return hovered ? 1.08 : 1
        const pos = slot.mapFromItem(panel, pointer.point.position)
        const distance = Math.abs(pos.x / slot.width - 0.5)
        if (distance >= 2 || pos.y < 0 || pos.y > slot.height) return 1
        return 1.04 + 0.04 * Math.cos(distance * Math.PI / 2)
    }
    // A user-supplied gear follows the app between its pinned and running
    // states. Keep desktop entries, app menus and the system icon theme intact.
    property string settingsIcon: StandardPaths.locate(StandardPaths.GenericDataLocation,
        "icons/hicolor/scalable/apps/mothership-gear.svg").toString() ? "mothership-gear" : ""
    DockBackdrop {
        id: backdropProbe
        parent: contours.icons?.parent ?? null
        display: contours.bar?.screen ?? -1
        geometry: contours.bar?.screenGeometry ?? Qt.rect(0, 0, 0, 0)
    }
    Connections {
        // Scripted wallpaper changes can skip PlasmaShell.wallpaperChanged.
        target: contours.bar?.corona ?? null
        function onConfigSynced() { Qt.callLater(backdropProbe.refresh) }
        function onScreenOwnerChanged() { Qt.callLater(backdropProbe.refresh) }
    }
    readonly property Item row: icons?.taskList ?? null

    // Use an ungrouped model so this also works with separate dock buttons
    // or when the dock filters out windows on another screen or desktop.
    property var windows: Tasks.TasksModel {
        groupMode: Tasks.TasksModel.GroupDisabled
        filterByVirtualDesktop: false
        filterByScreen: false
    }
    function showWindows(task) {
        if (!task?.appId || !icons?.activateWindowView || icons.dragSource) return
        const ids = []
        for (let i = 0; i < windows.count; ++i) {
            const index = windows.makeModelIndex(i)
            if (!windows.data(index, Tasks.AbstractTasksModel.IsWindow)
                || windows.data(index, Tasks.AbstractTasksModel.AppId) !== task.appId) continue
            const list = windows.data(index, Tasks.AbstractTasksModel.WinIdList) ?? []
            for (const id of list) if (id && !ids.includes(id)) ids.push(id)
        }
        // An empty Window View filter could show unrelated applications.
        if (ids.length) icons.activateWindowView(ids)
    }

    // One effect for both tasks and panel widgets. Never intercept pointer events.
    component Glow: Loader {
        id: glow
        required property Item glyph
        required property real intensity
        required property bool hovered
        required property Item zoomTarget
        property bool originalColors: false
        DockInk {
            glyph: glow.originalColors ? null : glow.glyph as Kirigami.Icon
            backdrop: backdropProbe
        }

        // Match Downloads' native motion. Scale the artwork, leaving input geometry alone.
        required property Item slot
        property real zoom: contours.magnification(slot, hovered)
        Behavior on zoom { NumberAnimation { duration: 130; easing.type: Easing.OutQuad } }
        readonly property Binding sizing: Binding {
            target: glow.zoomTarget
            property: "scale"
            value: glow.zoom
            when: contours.hoverEffects && !!glow.zoomTarget
            restoreMode: Binding.RestoreBindingOrValue
        }
        Component.onDestruction: sizing.when = false

        enabled: false
        z: -1
        opacity: contours.hoverEffects && glyph && glyph.visible ? intensity : 0
        Behavior on opacity { NumberAnimation { duration: 120; easing.type: Easing.OutQuad } }
        active: opacity > 0 && !!glyph
        sourceComponent: MultiEffect {
            source: glow.glyph
            brightness: 1
            colorization: 1
            colorizationColor: "#86ddff"
            blurEnabled: true
            blurMax: 16
            blur: 0.58
            autoPaddingEnabled: true
        }
    }

    component TaskGlow: Glow {
        id: task
        // Observe the real slot passively. DragThreshold cancels the hold when
        // Plasma starts reordering. Leave touch long-press menus to Plasma.
        TapHandler {
            parent: task.modelData
            acceptedButtons: Qt.LeftButton
            acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad
            acceptedModifiers: Qt.NoModifier
            gesturePolicy: TapHandler.DragThreshold
            onLongPressed: contours.showWindows(task.modelData)
        }
        required property var modelData
        slot: modelData
        originalColors: contours.settingsIcon !== ""
                        && ["systemsettings", "kdesystemsettings", "org.kde.systemsettings"].includes(modelData?.appId)
        Binding {
            id: gear
            target: task.glyph
            property: "source"
            value: contours.settingsIcon
            when: task.originalColors && !!task.glyph
            restoreMode: Binding.RestoreBindingOrValue
        }
        Component.onDestruction: gear.when = false
        readonly property var frame: modelData?.children.find(c => c.imagePath === "widgets/tasks") ?? null
        readonly property Item box: modelData?.children.find(c => c instanceof Loader && typeof c.adjustMargin === "function") ?? null
        glyph: box?.children.find(c => c instanceof Kirigami.Icon) ?? null
        parent: box
        anchors.fill: parent
        // The box carries the glyph, badge and glow together. The task keeps its slot.
        zoomTarget: box
        hovered: !!frame?.isHovered
        intensity: hovered ? 0.96 : frame?.basePrefix === "attention" ? 0.76 : 0
    }

    Instantiator {
        // Report readiness once, without logging names or tracking hover activity.
        property bool reported: false
        function reportReady() {
            if (reported || !count) return
            let ready = 0
            for (let i = 0; i < count; ++i) {
                const entry = objectAt(i) as TaskGlow
                if (entry?.glyph && entry.frame) ++ready
            }
            if (ready) {
                reported = true
                console.info("Mothership dock contours ready", ready, "of", count)
            }
        }
        onCountChanged: if (!reported && count > 0) Qt.callLater(reportReady)
        model: contours.row?.children.filter(t => t.isIcon && !t.inPopup) ?? []
        delegate: TaskGlow {}
    }

    // Only follow the three separate applets on the same panel as the task list.
    readonly property var panel: {
        let p = icons?.parent
        while (p && typeof p.itemFor !== "function") p = p.parent
        return p ?? null
    }
    readonly property var bar: icons?.plasmoid?.containment ?? null
    property var widgets: []
    function resolveWidgets() {
        const ids = ["org.kde.plasma.kickerdash", "local.mothership.stacks", "org.kde.plasma.trash"]
        widgets = panel && bar ? bar.applets.filter(a => ids.includes(a.pluginName))
            .map(a => panel.itemFor(a)).filter(item => !!item) : []
    }
    onPanelChanged: Qt.callLater(resolveWidgets)
    onBarChanged: Qt.callLater(resolveWidgets)
    Connections {
        target: contours.bar
        function onAppletsChanged() { Qt.callLater(contours.resolveWidgets) }
    }
    component WidgetGlow: Glow {
        required property var modelData
        slot: modelData
        // Downloads owns its own animation and stays enlarged with its fan open.
        Binding {
            target: stack ? button : null
            property: "waveScale"
            value: contours.magnification(modelData, hovered)
            when: contours.wave && contours.hoverEffects && stack && !!button
            restoreMode: Binding.RestoreBindingOrValue
        }
        zoomTarget: stack ? null : glyph
        readonly property bool trash: modelData?.plasmoid?.pluginName === "org.kde.plasma.trash"
        readonly property var view: modelData?.fullRepresentationItem ?? null
        readonly property bool stack: modelData?.plasmoid?.pluginName === "local.mothership.stacks"
        // The Downloads button is loaded only when its fan is enabled.
        readonly property Item button: stack ? (view?.children.find(c => c instanceof Loader)?.item ?? null) : view
        readonly property MouseArea mouse: button instanceof MouseArea ? button
            : (button?.children.find(c => c instanceof MouseArea) ?? null)
        // On first entry KDE's Trash tooltip can see the pointer one event
        // before its parent MouseArea. Observe both without covering the drop target.
        readonly property var tip: trash ? (button?.children.find(c => c instanceof PlasmaCore.ToolTipArea) ?? null) : null
        readonly property bool ready: !!glyph && !!mouse
        onReadyChanged: if (ready) Qt.callLater(widgetGlows.reportReady)
        glyph: button?.children.find(c => c instanceof Kirigami.Icon) ?? null
        parent: button
        x: glyph?.x ?? 0
        y: glyph?.y ?? 0
        width: glyph?.width ?? 0
        height: glyph?.height ?? 0
        scale: glyph?.scale ?? 1
        hovered: !!mouse?.containsMouse || !!tip?.containsMouse
        intensity: hovered ? 0.96 : 0
    }

    Instantiator {
        id: widgetGlows
        property bool reported: false
        function reportReady() {
            if (reported || !count) return
            for (let i = 0; i < count; ++i) {
                if (!(objectAt(i) as WidgetGlow)?.ready) return
            }
            reported = true
            console.info("Mothership widget glows ready", count)
        }
        onCountChanged: {
            reported = false
            if (count) Qt.callLater(reportReady)
        }
        model: contours.widgets
        delegate: WidgetGlow {}
    }
}
