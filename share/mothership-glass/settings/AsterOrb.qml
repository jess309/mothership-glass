// SPDX-License-Identifier: GPL-3.0-only
import QtQuick
import org.kde.layershell as Layer

Window {
    id: overlay
    title: "Aster"
    width: 120
    height: 120
    color: "transparent"
    flags: Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.WindowDoesNotAcceptFocus
           | Qt.NoDropShadowWindowHint
    Layer.Window.anchors: Layer.Window.AnchorTop | Layer.Window.AnchorRight
    Layer.Window.layer: Layer.Window.LayerOverlay
    Layer.Window.exclusionZone: 0
    Layer.Window.keyboardInteractivity: Layer.Window.KeyboardInteractivityNone
    Layer.Window.wantsToBeOnActiveScreen: true
    // KWin classifies unknown scopes as ordinary windows. Glass then refracts
    // the entire rectangular frame, even behind pixels with zero alpha.
    Layer.Window.scope: "tooltip"

    property string activity: "Thinking"
    property real energy: 0
    signal expandChat()
    signal endVoice()
    onClosing: event => {
        event.accepted = false
        overlay.endVoice()
    }

    // Draw at double resolution so that the thin arcs survive fractional scaling.
    Canvas {
        id: glass
        width: 240
        height: 240
        anchors.centerIn: parent
        scale: 0.5
        smooth: true
        property real phase: 0
        property real level: 0
        property real hue: 0
        property real motion: 0
        Timer {
            running: overlay.visible
            repeat: true
            interval: 33
            onTriggered: {
                const speaking = overlay.activity === "Speaking"
                const waiting = overlay.activity === "Thinking"
                glass.level += (overlay.energy - glass.level) * 0.3
                glass.motion += ((waiting ? 1.8 : speaking ? 1.28 : 0.73) - glass.motion) * 0.16
                glass.hue += ((waiting ? 0.5 : speaking ? 1 : 0) - glass.hue) * 0.12
                glass.phase += glass.motion * 0.035
                glass.requestPaint()
            }
        }
        onPaint: {
            const c = getContext("2d")
            c.reset()
            c.clearRect(0, 0, width, height)
            c.translate(120, 120)
            c.scale(2, 2)
            const p = phase, tau = Math.PI * 2
            const speak = overlay.activity === "Speaking"
            const waiting = overlay.activity === "Thinking"
            const sound = speak ? 0.56 + 0.25 * Math.sin(8*p) + 0.16 * Math.cos(14*p) : level
            const radius = 32.5 + Math.sin(p*3) * 1.2 + sound * 4
            function circle(r, brush) {
                c.fillStyle = brush
                c.beginPath()
                c.arc(0, 0, r, 0, tau)
                c.fill()
            }
            function light(x, y, r, core, edge) {
                const g = c.createRadialGradient(x, y, 0, x, y, r)
                g.addColorStop(0, core)
                g.addColorStop(1, edge)
                return g
            }
            const aura = c.createRadialGradient(0, 0, 20, 0, 0, 58)
            aura.addColorStop(0, "rgba(18,16,71,0.8)")
            aura.addColorStop(0.32, waiting ? "rgba(133,88,255,0.64)" :
                              speak ? "rgba(251,92,204,0.55)" : "rgba(30,193,255,0.59)")
            aura.addColorStop(0.56, "rgba(78,77,247,0.22)")
            aura.addColorStop(1, "rgba(86,80,254,0)")
            circle(59, aura)

            c.save()
            c.scale(radius/34, radius/34)
            const globe = c.createRadialGradient(-7, -10, 0, 0, 0, 35)
            globe.addColorStop(0, "#20226b")
            globe.addColorStop(0.63, "#060835")
            globe.addColorStop(0.9, "#101243")
            globe.addColorStop(1, "#969aff")
            circle(34, globe)
            c.clip()
            c.globalCompositeOperation = "lighter"
            const a = p + hue * 1.7
            const stops = [speak ? "rgba(247,70,65,0.97)" : "rgba(11,97,255,0.93)",
                           "rgba(212,32,155,0.97)", "rgba(77,42,220,0.96)",
                           speak ? "rgba(255,62,182,0.96)" : "rgba(0,228,245,0.99)"]
            for (let i = 0; i < 4; ++i) {
                const angle = a + i * tau/4
                circle(35, light(Math.cos(angle)*26, Math.sin(angle)*26, 31, stops[i], "rgba(0,0,0,0)"))
            }
            // Twisted sheets of light with independently moving edges and fine filaments.
            function ribbon(angle, offset, bend, tone, hot) {
                c.save()
                c.rotate(angle)
                const y = offset, b = bend
                const g = c.createLinearGradient(-33, -16, 31, 14)
                g.addColorStop(0, "rgba(0,0,0,0)")
                g.addColorStop(0.30, tone)
                g.addColorStop(0.51, "rgba(79,65,151,0.19)")
                g.addColorStop(0.68, hot)
                g.addColorStop(1, "rgba(0,0,0,0)")
                c.beginPath()
                c.moveTo(-38, y-10)
                c.bezierCurveTo(-16, y+b, 8, y-b, 39, y+9)
                c.bezierCurveTo(12, y-b*0.35+14, -21, y+b*0.3+11, -38, y-10)
                c.fillStyle = g
                c.fill()
                c.strokeStyle = g
                for (let j = 0; j < 5; ++j) {
                    c.beginPath()
                    c.moveTo(-38, y-10)
                    c.bezierCurveTo(-16, y+b-j*4, 8, y-b+j*2, 39, y+9)
                    c.lineWidth = j === 0 ? 1.6 : 0.48
                    c.stroke()
                }
                c.restore()
            }
            const bend = 34 + Math.sin(p*3) * 17 + sound*25
            ribbon(-0.42 + 0.33*Math.sin(p) + hue, -6, bend,
                   "rgba(22,242,252,0.66)", "rgba(23,141,250,0.37)")
            ribbon(0.64 + 0.25*Math.cos(p*2) - hue, 0, -bend,
                   "rgba(253,65,171,0.44)", "rgba(255,120,61,0.69)")
            ribbon(2.87 - p*0.38, -3, 31*Math.cos(p*1.7),
                   "rgba(58,84,254,0.38)", "rgba(17,245,204,0.56)")
            circle(34, light(4*Math.sin(p), -2, 15, "rgba(195,252,255,0.88)", "rgba(32,78,250,0)"))
            const corona = c.createRadialGradient(0, 0, 23, 0, 0, 34)
            corona.addColorStop(0, "rgba(0,0,0,0)")
            corona.addColorStop(0.8, "rgba(117,154,254,0.18)")
            corona.addColorStop(1, "rgba(200,244,255,0.67)")
            circle(34, corona)
            circle(34, light(-12, -24, 15, "rgba(211,249,255,0.73)", "rgba(0,0,0,0)"))
            c.restore()

            if (waiting) {
                c.strokeStyle = "rgba(223,217,255,0.94)"
                c.lineCap = "round"
                c.lineWidth = 1.7
                for (let arm = 0; arm < 3; ++arm) {
                    const start = p*2 + arm*tau/3
                    c.beginPath()
                    c.arc(0, 0, radius+4, start, start+0.8)
                    c.stroke()
                }
            }
        }
    }

    Item {
        anchors.centerIn: parent
        width: 90
        height: 90
        Accessible.role: Accessible.Button
        Accessible.name: "Aster · " + overlay.activity + " · Open chat"
        Accessible.onPressAction: overlay.expandChat()
        HoverHandler { id: hover; cursorShape: Qt.PointingHandCursor }
        TapHandler { onTapped: overlay.expandChat() }
        TapHandler { acceptedButtons: Qt.RightButton; onTapped: overlay.endVoice() }
    }
    Rectangle {
        id: stop
        objectName: "stopVoice"
        x: 80
        y: 14
        width: 26
        height: 26
        radius: 13
        color: stopMouse.containsMouse ? "#d64164" : "#e41b2040"
        border.color: "#bcffffff"
        opacity: hover.hovered || stopMouse.containsMouse ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: 100 } }
        Accessible.role: Accessible.Button
        Accessible.name: "Stop voice"
        Accessible.onPressAction: overlay.endVoice()
        Rectangle {
            anchors.centerIn: parent
            width: 10
            height: 10
            radius: 2
            color: "white"
        }
        MouseArea {
            id: stopMouse
            anchors.fill: parent
            cursorShape: Qt.PointingHandCursor
            hoverEnabled: true
            onClicked: overlay.endVoice()
        }
    }
}
