// SPDX-License-Identifier: GPL-3.0-only
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore

PlasmoidItem {
    id: root
    GlassPalette { id: glass }
    preferredRepresentation: compactRepresentation
    toolTipMainText: "Control Center"
    toolTipSubText: "Wireless, focus, display, sound, media and tray apps"
    hideOnWindowDeactivate: true
    activationTogglesExpanded: true
    Plasmoid.status: PlasmaCore.Types.ActiveStatus
    compactRepresentation: T.Button {
        id: trigger
        Layout.minimumWidth: 28
        Layout.preferredWidth: 32
        Layout.minimumHeight: 22
        implicitWidth: 32
        implicitHeight: 28
        hoverEnabled: true
        Accessible.name: root.toolTipMainText
        property bool openOnPress: false
        onPressed: openOnPress = root.expanded
        onClicked: root.expanded = !openOnPress
        background: Rectangle {
            radius: 7
            color: root.expanded ? "#49ffffff" : trigger.hovered || trigger.visualFocus ? "#25ffffff" : "transparent"
            anchors.fill: parent
            anchors.margins: 1
        }
        contentItem: Item {
            Item {
                id: symbol
                // The clear bar can use a different palette from the popup.
                readonly property color ink: glass.light ? Kirigami.Theme.textColor : glass.primary
                readonly property color cutout: glass.light ? Kirigami.Theme.backgroundColor : "#273243"
                anchors.centerIn: parent
                width: Math.max(14, Math.min(20, parent.width - 4, (parent.height - 4) * 1.22))
                height: width * 0.8
                Repeater {
                    model: 2
                    Rectangle {
                        required property int index
                        width: symbol.width
                        height: symbol.height * 0.43
                        y: index === 0 ? 0 : symbol.height - height
                        radius: height / 2
                        color: index === 0 ? symbol.ink : "#66131c2b"
                        border.color: symbol.ink
                        border.width: 1.2
                        Rectangle {
                            height: parent.height * 0.59
                            width: height
                            radius: height / 2
                            anchors.verticalCenter: parent.verticalCenter
                            x: parent.index === 0 ? parent.height * 0.22 : parent.width - width - parent.height * 0.22
                            color: parent.index === 0 ? symbol.cutout : symbol.ink
                        }
                    }
                }
            }
        }
    }
    // Share the panel's existing tray. Its applets and menus stay owned by Plasma.
    readonly property var panelTray: Plasmoid.containment?.applets.find(
        a => a.pluginName === "org.kde.plasma.systemtray") ?? null
    // Keep Plasma's tray host for live status items, shortcuts and native popups.
    // Collapse only its panel slot. Edit mode and removal restore Plasma's bindings.
    readonly property Item panelLayout: parent?.isAppletContainer ? parent.parent : null
    readonly property Item traySlot: panelTray && panelLayout
        ? panelLayout.children.find(slot => slot.applet?.plasmoid === panelTray) ?? null : null
    readonly property bool mergeTray: Plasmoid.configuration.integrateTray && !!traySlot && !!panelTray?.systemTrayModel
                                      && Plasmoid.location === PlasmaCore.Types.TopEdge
                                      && !Plasmoid.containment?.corona?.editMode
    Binding {
        target: root.traySlot
        property: "clip"
        value: true
        when: root.mergeTray
        restoreMode: Binding.RestoreBindingOrValue
    }
    Binding {
        target: root.traySlot?.Layout ?? null
        property: "minimumWidth"
        value: 0
        when: root.mergeTray
        restoreMode: Binding.RestoreBindingOrValue
    }
    Binding {
        target: root.traySlot?.Layout ?? null
        property: "preferredWidth"
        value: 0
        when: root.mergeTray
        restoreMode: Binding.RestoreBindingOrValue
    }
    Binding {
        target: root.traySlot?.Layout ?? null
        property: "maximumWidth"
        value: 0
        when: root.mergeTray
        restoreMode: Binding.RestoreBindingOrValue
    }
    // A pair of expanding spacers around the clock marks a centered group.
    // Measure by layout index, since live panel edits can change the visual
    // order without changing the order in which the children were created.
    readonly property var clockBalance: {
        if (!traySlot || Plasmoid.location !== PlasmaCore.Types.TopEdge || Plasmoid.containment?.corona?.editMode) return null
        const slots = Array.from(panelLayout.children)
            .filter(s => s.isAppletContainer && s.visible && s.applet)
            .sort((a, b) => a.index - b.index)
        const isSpring = s => s?.applet?.plasmoid?.pluginName === "org.kde.plasma.panelspacer"
                               && s.applet.plasmoid.configuration.expanding
        const i = slots.findIndex(s => s.applet.plasmoid?.pluginName === "org.kde.plasma.digitalclock")
        if (i < 1 || !isSpring(slots[i - 1]) || !isSpring(slots[i + 1])
            || slots.filter(isSpring).length !== 2) return null
        const gap = panelLayout.columnSpacing
        const size = s => Math.min(s.Layout.maximumWidth, Math.max(s.Layout.minimumWidth, s.Layout.preferredWidth))
        const total = list => list.reduce((sum, s) => sum + size(s) + gap, 0)
        const half = (panelLayout.width - size(slots[i])) / 2 - gap
        const left = half - total(slots.slice(0, i - 1))
        const right = half - total(slots.slice(i + 2))
        if (left < 1 || right < 1) return null
        return { slot: slots[i + 1], width: Math.floor(right) }
    }
    Binding {
        target: root.clockBalance?.slot.Layout ?? null
        property: "minimumWidth"
        when: !!root.clockBalance
        value: root.clockBalance?.width ?? 0
        restoreMode: Binding.RestoreBindingOrValue
    }
    Binding {
        target: root.clockBalance?.slot.Layout ?? null
        property: "maximumWidth"
        when: !!root.clockBalance
        value: root.clockBalance?.width ?? 0
        restoreMode: Binding.RestoreBindingOrValue
    }
    FocusController { id: focusController }
    fullRepresentation: ControlPanel {
        focusModes: focusController
        tray: root.panelTray
        trayColumns: Plasmoid.configuration.trayColumns
        showLabels: Plasmoid.configuration.showLabels
        showMedia: Plasmoid.configuration.showMedia
        showTools: Plasmoid.configuration.showTools
        popupOpen: root.expanded
        onDismiss: root.expanded = false
    }
}
