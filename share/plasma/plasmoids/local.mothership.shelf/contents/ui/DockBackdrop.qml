// SPDX-License-Identifier: GPL-3.0-only
pragma ComponentBehavior: Bound
import QtQuick
import org.kde.ksvg as KSvg
import org.kde.plasma.workspace.dbus as DBus
import "Contrast.js" as Contrast

// The only sources are the configured local wallpaper, the panel SVG and
// individual icon items. No window or desktop capture, polling or disk cache.
Item {
    id: root
    required property int display
    required property rect geometry
    readonly property string theme: KSvg.ImageSet.imageSetName
    property var paper: null
    property var glass: null
    property int revision: 0
    property color base: "transparent"
    enabled: false
    opacity: 0

    Canvas { id: sampler; width: 192; height: 32 }
    readonly property bool ready: sampler.available && !!Window.window
    function sample(item, w, h, callback) {
        if (!ready || !item || item.width < 1 || item.height < 1) return
        item.grabToImage(result => {
            if (!result || !sampler.available) return
            const ctx = sampler.getContext("2d")
            ctx.clearRect(0, 0, w, h)
            ctx.drawImage(result.url, 0, 0, w, h)
            callback(ctx.getImageData(0, 0, w, h).data)
        }, Qt.size(w, h))
    }

    function clearWallpaper() {
        wallpaper.source = ""
        paper = null
        base = "transparent"
    }
    function refresh() {
        const request = ++revision
        if (!ready || display < 0) {
            clearWallpaper()
            return
        }
        DBus.SessionBus.asyncCall({
            service: "org.kde.plasmashell", path: "/PlasmaShell",
            iface: "org.kde.PlasmaShell", member: "wallpaper",
            arguments: [new DBus.uint32(display)]
        }, reply => {
            if (request !== revision) return
            const config = reply.value ?? {}
            const color = config.Color?.[0]?.value
            base = color === undefined ? "transparent"
                 : Qt.rgba(((color >> 16)&255)/255, ((color >> 8)&255)/255, (color&255)/255, 1)
            const path = String(config.Image || "")
            if (!["org.kde.image", "org.kde.slideshow"].includes(String(config.wallpaperPlugin))
                    || !/^(file:\/\/)?\//.test(path)) {
                paper = null
                wallpaper.source = ""
                return
            }
            const mode = Number(config.FillMode ?? Image.PreserveAspectCrop)
            const url = Qt.resolvedUrl(path.startsWith("/")
                ? encodeURI(path).replace(/#/g,"%23").replace(/\?/g,"%3F") : path)
            if (wallpaper.source.toString() === url.toString() && wallpaper.fillMode === mode && paper) return
            paper = null
            wallpaper.fillMode = mode
            wallpaper.source = url
            if (wallpaper.status === Image.Ready) Qt.callLater(wallpaper.read)
        }, () => { if (request === revision) clearWallpaper() })
    }
    // Older Plasma versions have SessionBus but no SignalWatcher. They
    // can still update via the shell's configSynced signal in Contours.
    Loader {
        active: root.display >= 0
        source: "WallpaperWatcher.qml"
        onLoaded: item.changed.connect(screen => {
            if (screen === root.display) root.refresh()
        })
    }
    onDisplayChanged: Qt.callLater(refresh)
    onReadyChanged: {
        Qt.callLater(refresh)
        if (ready) Qt.callLater(tile.read)
    }
    onGeometryChanged: Qt.callLater(refresh)

    // Render the configured crop at thumbnail size. Only the bottom strip
    // is needed for the dock, even on a very large display.
    Item {
        id: strip
        width: 192
        height: 12
        clip: true
        Image {
            id: wallpaper
            width: strip.width
            height: Math.max(strip.height, Math.round(width * root.geometry.height / Math.max(1, root.geometry.width)))
            anchors.bottom: parent.bottom
            sourceSize: Qt.size(width, height)
            asynchronous: true
            cache: false
            onStatusChanged: {
                if (status === Image.Ready) Qt.callLater(read)
                if (status === Image.Error) root.paper = null
            }
            function read() {
                if (status !== Image.Ready || root.display < 0) return
                const request = root.revision
                root.sample(strip, strip.width, strip.height, pixels => {
                    if (request === root.revision) root.paper = pixels
                })
            }
        }
    }
    KSvg.SvgItem {
        id: tile
        width: 8; height: 32
        svg: KSvg.Svg {
            imagePath: "widgets/panel-background"
            onRepaintNeeded: Qt.callLater(tile.read)
        }
        elementId: "south-center"
        function read() { root.sample(tile, 1, 32, pixels => root.glass = pixels) }
        Component.onCompleted: Qt.callLater(read)
    }

    function behind(glyph) {
        if (!glyph || !glass || !geometry.width || (!paper && !base.a)) return -1
        // mapToGlobal alone doesn't notify bindings when launchers move.
        let x = glyph.width/2 + (glyph.Window.window?.x ?? 0) - geometry.x
        for (let item = glyph; item; item = item.parent) x += item.x
        const center = Math.round(x * strip.width / geometry.width)
        const y = Math.max(0, strip.height - 1 - Math.floor(
            (glyph.Window.window?.height ?? 64) * .6 * strip.width / geometry.width))
        let sum = 0, n = 0
        // The upper part of a Snow Leopard icon sits above the glass rail.
        // Weight that exposed area as well as the part on the glass.
        for (const row of [6, 10, 12, 18, 22]) {
            const a = glass[row*4+3] / 255
            for (let dx = -2; dx <= 2; ++dx) {
                const i = (y*strip.width + Math.min(strip.width-1, Math.max(0, center+dx))) * 4
                const alpha = paper ? paper[i+3] / 255 : 0
                if (alpha < 1 && !base.a) continue
                const mix = (c, fallback) => {
                    const value = (alpha ? paper[i+c]*alpha : 0) + 255*fallback*(1-alpha)
                    return value*(1-a) + glass[row*4+c]*a
                }
                sum += Contrast.luminance(mix(0,base.r), mix(1,base.g), mix(2,base.b))
                ++n
            }
        }
        return n ? sum/n : -1
    }
}
