// SPDX-License-Identifier: GPL-3.0-only
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Effects
import QtQml.Models
import org.kde.kirigami as Kirigami
import org.kde.plasma.core as PlasmaCore

Item {
    id: contours
    property var icons
    readonly property Item row: icons?.taskList ?? null

    // One effect for both tasks and panel widgets. Never intercept pointer events.
    component Glow: Loader {
        id: glow
        required property Item glyph
        required property real intensity
        required property bool hovered
        required property Item zoomTarget
        property real restScale: 1

        // Match Downloads' native motion. Scale the artwork, leaving input geometry alone.
        property real zoom: hovered && zoomTarget ? 1.08 : 1
        Behavior on zoom { NumberAnimation { duration: 130; easing.type: Easing.OutQuad } }
        readonly property Binding sizing: Binding {
            target: glow.zoomTarget
            property: "scale"
            value: glow.restScale * glow.zoom
            when: !!glow.zoomTarget
            restoreMode: Binding.RestoreBindingOrValue
        }
        Component.onDestruction: sizing.when = false

        enabled: false
        z: -1
        opacity: glyph && glyph.visible ? intensity : 0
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
        required property var modelData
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
        // Downloads already scales itself, including when its fan is open.
        zoomTarget: stack ? null : glyph
        readonly property bool trash: modelData?.plasmoid?.pluginName === "org.kde.plasma.trash"
        restScale: trash ? 0.75 : 1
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
