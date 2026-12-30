// SPDX-License-Identifier: GPL-3.0-only
import QtQuick
import QtQuick.Shapes

Item {
    id: icon
    property string glyph: ""
    property color ink: "#f7faff"
    implicitWidth: 20
    implicitHeight: 20
    function drawing(id) {
        switch (id) {
        case "wifi": return "M2 8Q12 -1 22 8M5.5 11.7Q12 5.7 18.5 11.7M9 15.2Q12 12 15 15.2M11.7 18.8h.6"
        case "bluetooth": return "M6 6l12 11-6 5V2l6 5L6 18"
        case "network": return "M4 4h16q2 0 2 2v9q0 2-2 2H4q-2 0-2-2V6q0-2 2-2ZM12 17v4m-5 0h10"
        case "focus": return "M20.6 14.2A9.1 9.1 0 0 1 9.8 3.4a8.9 8.9 0 1 0 10.8 10.8Z"
        case "sun": return "M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0ZM12 1.5v2m0 17v2M1.5 12h2m17 0h2M4.5 4.5 6 6m12 12 1.5 1.5M19.5 4.5 18 6M6 18l-1.5 1.5"
        case "volume": return "M3 9h4l6-5v16l-6-5H3ZM16 9q3 3 0 6m3-9q6 6 0 12"
        case "mute": return "M3 9h4l6-5v16l-6-5H3ZM17 10l4 4m0-4-4 4"
        case "mic": return "M9 5a3 3 0 0 1 6 0v6a3 3 0 0 1-6 0ZM5 10v1a7 7 0 0 0 14 0v-1M12 18v4m-4 0h8"
        case "micOff": return "M9 5a3 3 0 0 1 6 0v5M9 9v2a3 3 0 0 0 4.5 2.6M5 10v1a7 7 0 0 0 12 5M12 18v4m-4 0h8M3 3l18 18"
        case "wake": return "M3 10v4M7.5 6v12M12 3v18M16.5 7v10M21 10v4"
        case "appearance": return "M21 12A9 9 0 1 0 3 12a9 9 0 0 0 18 0M12 3v18a9 9 0 0 0 0-18Z"
        case "settings": return "M2.5 6h8m4 0h7M2.5 12h3m4 0h12M2.5 18h12m4 0h3M10.5 4h4v4h-4ZM5.5 10h4v4h-4ZM14.5 16h4v4h-4Z"
        case "next": return "M5 5l10 7-10 7ZM18 5v14"
        case "previous": return "M19 5 9 12l10 7ZM6 5v14"
        case "play": return "M6 4l13 8-13 8Z"
        case "pause": return "M6.5 5h3v14h-3ZM14.5 5h3v14h-3Z"
        case "music": return "M10 17V6l10-3v12M10 17a3.5 3 0 1 1-7 0 3.5 3 0 1 1 7 0M20 15a3.5 3 0 1 1-7 0 3.5 3 0 1 1 7 0M10 9l10-3"
        case "chevron": return "M9 5l7 7-7 7"
        case "back": return "M15 5l-7 7 7 7"
        case "check": return "M4 12l5 5L20 6"
        default: return ""
        }
    }
    Shape {
        width: 24
        height: 24
        anchors.centerIn: parent
        scale: Math.min(icon.width, icon.height) / 24
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeWidth: icon.glyph === "chevron" ? 2.4 : 1.9
            strokeColor: icon.ink
            capStyle: ShapePath.RoundCap
            joinStyle: ShapePath.RoundJoin
            fillColor: ["play","pause","next","previous","focus","appearance"].indexOf(icon.glyph) !== -1 ? icon.ink : "transparent"
            PathSvg { path: icon.drawing(icon.glyph) }
        }
    }
}
