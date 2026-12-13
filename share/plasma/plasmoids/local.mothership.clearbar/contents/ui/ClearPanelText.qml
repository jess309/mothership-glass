// SPDX-License-Identifier: GPL-3.0-only
import QtQuick
import org.kde.kirigami as Kirigami

// Give only the transparent top panel light foregrounds. Popups live in
// separate windows and must keep their dark text on light glass.
Item {
    id: root
    required property bool active
    required property Item panel
    readonly property QtObject colors: panel ? panel.Kirigami.Theme : null
    visible: false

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
