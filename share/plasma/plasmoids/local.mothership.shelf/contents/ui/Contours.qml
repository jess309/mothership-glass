// SPDX-License-Identifier: GPL-3.0-only
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Effects
import QtQml.Models
import org.kde.kirigami as Kirigami

Item {
    id: contours
    property var icons
    readonly property Item row: icons?.taskList ?? null
    Instantiator {
        // Report readiness once, without logging names or tracking hover activity.
        property bool reported: false
        function reportReady() {
            if (reported || !count) return
            let ready = 0
            for (let i = 0; i < count; ++i) {
                const entry = objectAt(i)
                if (entry?.glyph && entry.frame) ++ready
            }
            if (ready) {
                reported = true
                console.info("Mothership dock contours ready", ready, "of", count)
            }
        }
        onCountChanged: if (!reported && count > 0) Qt.callLater(reportReady)
        model: contours.row?.children.filter(t => t.isIcon && !t.inPopup) ?? []
        delegate: Loader {
            id: halo
            required property var modelData
            readonly property var frame: modelData?.children.find(c => c.imagePath === "widgets/tasks") ?? null
            readonly property Item box: modelData?.children.find(c => c instanceof Loader && typeof c.adjustMargin === "function") ?? null
            readonly property Item glyph: box?.children.find(c => c instanceof Kirigami.Icon) ?? null
            // Sibling behind the icon, outside the badge's rendering path.
            parent: box
            anchors.fill: parent
            enabled: false
            z: -1
            opacity: !glyph || !frame ? 0 : frame.isHovered ? 0.96 : frame.basePrefix === "attention" ? 0.76 : 0
            Behavior on opacity { NumberAnimation { duration: 120; easing.type: Easing.OutQuad } }
            active: opacity > 0 && !!glyph
            sourceComponent: MultiEffect {
                source: halo.glyph
                brightness: 1
                colorization: 1
                colorizationColor: "#86ddff"
                blurEnabled: true
                blurMax: 16
                blur: 0.58
                autoPaddingEnabled: true
            }
        }
    }
}
