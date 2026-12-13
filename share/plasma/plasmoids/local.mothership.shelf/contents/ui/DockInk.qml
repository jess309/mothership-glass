// SPDX-License-Identifier: GPL-3.0-only
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Effects
import org.kde.kirigami as K
import "Contrast.js" as Contrast

Item {
    id: ink
    required property K.Icon glyph
    required property DockBackdrop backdrop
    property var artwork: null
    property int revision: 0
    readonly property real background: backdrop ? backdrop.behind(glyph) : -1
    readonly property real shift: Contrast.correction(artwork, background)
    readonly property bool tint: !!glyph && Math.abs(shift) === 1
    readonly property bool lift: !!glyph && shift > 0 && shift < 1
                                  && GraphicsInfo.api !== GraphicsInfo.Software
                                  && GraphicsInfo.api !== GraphicsInfo.Unknown
    readonly property bool ready: !!glyph && glyph.valid
                                  && glyph.width > 0 && !!backdrop?.ready
    enabled: false
    visible: false
    function reset() {
        ++revision
        artwork = null
        if (ready) settle.restart()
    }
    Component.onDestruction: {
        layerBinding.when = false
        effectBinding.when = false
        maskBinding.when = false
        colorBinding.when = false
    }
    onReadyChanged: reset()
    onGlyphChanged: reset()
    Connections {
        target: ink.glyph
        function onSourceChanged() { ink.reset() }
    }
    Connections {
        target: ink.backdrop
        function onThemeChanged() { ink.reset() }
    }
    Timer {
        id: settle
        interval: 85
        onTriggered: {
            if (!ink.ready) return
            const request = ink.revision
            ink.backdrop.sample(ink.glyph, 24, 24, pixels => {
                if (request === ink.revision) ink.artwork = Contrast.artwork(pixels)
            })
        }
    }
    // Scope the ink to the source glyph. Badges, fan entries, indicators and
    // hit regions are siblings and keep their native rendering and behavior.
    Binding {
        id: maskBinding
        target: ink.glyph
        property: "isMask"
        value: true
        when: ink.tint
        restoreMode: Binding.RestoreBindingOrValue
    }
    Binding {
        id: colorBinding
        target: ink.glyph
        property: "color"
        value: ink.shift > 0 ? "#f7fbff" : "#172438"
        when: ink.tint
        restoreMode: Binding.RestoreBindingOrValue
    }
    Component {
        id: brighten
        MultiEffect {
            autoPaddingEnabled: false
            contrast: -ink.shift
            brightness: ink.shift / 2
        }
    }
    Binding {
        id: effectBinding
        target: ink.glyph?.layer ?? null
        property: "effect"
        value: brighten
        when: ink.lift
        restoreMode: Binding.RestoreBindingOrValue
    }
    Binding {
        id: layerBinding
        target: ink.glyph?.layer ?? null
        property: "enabled"
        value: true
        when: ink.lift
        restoreMode: Binding.RestoreBindingOrValue
    }
}
