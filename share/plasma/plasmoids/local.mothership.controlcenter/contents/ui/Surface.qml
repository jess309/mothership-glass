// SPDX-License-Identifier: GPL-3.0-only
import QtQuick

// Plasma's AppletPopup supplies the Mothership Glass frame and KWin blur mask.
// Draw just the translucent rim and a light wash over the composited background.
Rectangle {
    id: surface
    GlassPalette { id: glass }
    radius: 16
    color: glass.light ? "#50ffffff" : "#19152235"
    border.width: 1
    border.color: "#32dcefff"
    Rectangle {
        anchors.fill: parent
        anchors.margins: 1
        radius: surface.radius - 1
        gradient: Gradient {
            GradientStop { position: 0; color: "#35dcfdff" }
            GradientStop { position: 0.045; color: "#1ba4d1ff" }
            GradientStop { position: 0.6; color: "#0e95c6ff" }
            GradientStop { position: 0.96; color: "#0bd1c9ff" }
            GradientStop { position: 1; color: "#1cd1c9ff" }
        }
    }
}
