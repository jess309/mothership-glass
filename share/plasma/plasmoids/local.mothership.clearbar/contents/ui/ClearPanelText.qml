// SPDX-License-Identifier: GPL-3.0-only
import QtQuick
import QtQuick.Effects
import org.kde.kirigami as Kirigami

// Give only the transparent top panel light foregrounds. Popups live in
// separate windows and must keep their dark text on light glass.
Item {
    id: root
    required property bool active
    required property Item panel
    readonly property QtObject colors: panel ? panel.Kirigami.Theme : null
    visible: false
    property bool outline: active
    // The clear panel requests no blur, so Glass cannot adapt its background.
    // Shade only the existing artwork, leaving the space between items clear.
    Component {
        id: edge
        MultiEffect {
            shadowEnabled: true
            shadowColor: "#071220"
            shadowBlur: 0.32
            blurMax: 6
            shadowHorizontalOffset: 0
            shadowVerticalOffset: 1
            shadowOpacity: 1
        }
    }
    readonly property bool shade: outline && !!panel &&
        GraphicsInfo.api !== GraphicsInfo.Software && GraphicsInfo.api !== GraphicsInfo.Unknown
    Binding {
        target: root.panel?.layer ?? null
        property: "effect"
        value: edge
        when: root.shade
        restoreMode: Binding.RestoreBindingOrValue
    }
    Binding {
        target: root.panel?.layer ?? null
        property: "enabled"
        value: true
        when: root.shade
        restoreMode: Binding.RestoreBindingOrValue
    }

    Binding {
        target: root.colors
        property: "inherit"
        value: false
        when: root.active && !!root.colors
        restoreMode: Binding.RestoreBindingOrValue
    }
    Binding {
        target: root.colors
        property: "colorSet"
        value: Kirigami.Theme.Complementary
        when: root.active && !!root.colors
        restoreMode: Binding.RestoreBindingOrValue
    }
}
