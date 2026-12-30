// SPDX-License-Identifier: GPL-3.0-only
pragma ComponentBehavior: Bound
import QtQuick
import org.kde.plasma.private.brightnesscontrolplugin as Display

QuickMenu {
    id: menu
    required property bool available
    required property real fraction
    signal moved(real amount)
    signal settings(string page)
    title: available ? "Brightness  ·  " + Math.round(fraction * 100) + "%" : "Display options"

    Repeater {
        model: menu.available ? [0.25, 0.5, 0.75, 1] : []
        delegate: MenuChoice {
            required property real modelData
            text: Math.round(modelData * 100) + "%"
            selected: Math.round(menu.fraction * 100) === modelData * 100
            onClicked: menu.moved(modelData)
        }
    }
    MenuChoice {
        text: "Dark Mode"
        Accessible.role: Accessible.CheckBox
        selected: Display.DarkModeControl.darkMode
        onClicked: Display.DarkModeControl.darkMode = !selected
    }
    MenuChoice {
        text: "Pause Night Light"
        Accessible.role: Accessible.CheckBox
        selected: Display.NightLightInhibitor.inhibited
        onClicked: Display.NightLightInhibitor.toggleInhibition()
    }
    Display.KeyboardBrightnessControl { id: keys }
    Level {
        width: parent.width
        visible: keys.isBrightnessAvailable && keys.brightnessMax > 0
        title: "Keyboard brightness"
        actionLabel: "Keyboard backlight"
        glyph: "sun"
        fraction: keys.brightnessMax > 0 ? keys.brightness / keys.brightnessMax : 0
        hint: Math.round(fraction * 100) + "%"
        hasOptions: false
        onMoved: amount => keys.brightness = Math.round(amount * keys.brightnessMax)
        onIconClicked: keys.brightness = keys.brightness > 0 ? 0 : keys.brightnessMax
    }
    MenuChoice {
        text: "Night Light Settings…"
        Accessible.role: Accessible.Button
        onClicked: menu.settings("kcm_nightlight")
    }
    MenuChoice {
        text: "Display Settings…"
        Accessible.role: Accessible.Button
        onClicked: menu.settings("kcm_kscreen")
    }
}
