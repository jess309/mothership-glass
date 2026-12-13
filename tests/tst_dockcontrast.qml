// SPDX-License-Identifier: GPL-3.0-only
pragma ComponentBehavior: Bound
import QtQuick
import QtTest
import org.kde.kirigami as K
import "../share/plasma/plasmoids/local.mothership.shelf/contents/ui" as Shelf
import "../share/plasma/plasmoids/local.mothership.shelf/contents/ui/Contrast.js" as Contrast

Item {
    id: scene
    width: 384; height: 80
    Shelf.DockBackdrop {
        id: backdrop
        display: -1
        geometry: Qt.rect(scene.Window.window?.x ?? 0, 0, scene.width, 240)
    }
    K.Icon {
        id: icon
        width: 48; height: 48
        color: "#252a33"
        isMask: false
    }
    Loader {
        id: effects
        sourceComponent: Shelf.DockInk { glyph: icon; backdrop: backdrop }
    }

    TestCase {
        name: "DockContrast"
        when: windowShown
        function test_palette() {
            const gray = Contrast.artwork([31, 31, 33, 255, 255, 255, 255, 0, 0, 0, 0, 30])
            verify(gray.mono)
            compare(Contrast.correction(gray, .08), 1)
            compare(Contrast.correction(gray, .85), 0)
            compare(Contrast.correction(gray, -1), 0)
            compare(Contrast.correction({luma:.87, mono:true}, .92), -1)
            const navy = Contrast.artwork([20, 26, 84, 255, 50, 56, 60, 255])
            verify(!navy.mono)
            const lift = Contrast.correction(navy, .04)
            verify(lift > 0 && lift < .5)
            compare(Contrast.correction(navy, .88), 0)
            compare(Contrast.correction(Contrast.artwork([0,165,223,255]), .06), 0)
            compare(Contrast.correction(Contrast.artwork([0,0,0,0]), .06), 0)
        }

        function test_local_and_reversible() {
            tryVerify(() => backdrop.ready && !!effects.item)
            wait(150)
            const pixels = []
            for (let i = 0; i < 192*12; ++i) {
                const v = i%192 < 96 ? 12 : 240
                pixels.push(v,v,v,255)
            }
            backdrop.glass = Array(128).fill(0)
            backdrop.paper = pixels
            effects.item.artwork = {luma:.02, mono:true}
            tryCompare(icon, "isMask", true)
            compare(icon.color.toString(), "#f7fbff")
            icon.x = 280
            tryCompare(icon, "isMask", false)
            compare(icon.color.toString(), "#252a33")
            icon.x = 0
            tryCompare(icon, "isMask", true)
            backdrop.glass = Array(128).fill(255)
            tryCompare(icon, "isMask", false)
            backdrop.glass = Array(128).fill(0)
            tryCompare(icon, "isMask", true)
            effects.active = false
            tryCompare(icon, "isMask", false)
            compare(icon.color.toString(), "#252a33")
        }
    }
}
