// SPDX-License-Identifier: GPL-3.0-only
import QtQuick
import QtQuick.Effects

// A narrow texture of the icon row, never the desktop or a window preview.
// ShaderEffectSource updates on scene changes, with no polling or CPU readback.
Item {
    id: mirror
    required property Item icons
    parent: icons?.parent ?? null
    x: icons?.x ?? 0
    y: (icons?.y ?? 0) + Math.round((icons?.height ?? 0) * 0.80)
    width: icons?.width ?? 0
    height: Math.max(1, Math.round((icons?.height ?? 0) * 0.145))
    visible: !!icons && icons.visible && width > 0 && icons.height >= 28
    enabled: false
    z: (icons?.z ?? 0) + 1

    ShaderEffectSource {
        id: strip
        visible: false
        sourceItem: mirror.visible ? mirror.icons : null
        sourceRect: Qt.rect(0, (mirror.icons?.height ?? 0) * 0.54,
                           mirror.width, (mirror.icons?.height ?? 0) * 0.26)
        textureMirroring: ShaderEffectSource.NoMirroring
        smooth: true
        live: true
    }

    Rectangle {
        id: fade
        visible: false
        anchors.fill: parent
        layer.enabled: true
        gradient: Gradient {
            GradientStop { position: 0; color: "white" }
            GradientStop { position: 1; color: "transparent" }
        }
    }

    MultiEffect {
        anchors.fill: parent
        source: strip
        opacity: 0.42
        autoPaddingEnabled: false
        maskEnabled: true
        maskSource: fade
        maskThresholdMin: 0.5
        maskSpreadAtMin: 1.0
    }
}
