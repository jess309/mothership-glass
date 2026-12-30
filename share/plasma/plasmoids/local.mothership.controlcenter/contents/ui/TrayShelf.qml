// SPDX-License-Identifier: GPL-3.0-only
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Templates as T
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid

Surface {
    id: shelf
    GlassPalette { id: glass }
    required property var tray
    required property int trayColumns
    required property bool showLabels
    required property bool showTools
    property bool expanded: false
    property string filter: "All items"
    onShowToolsChanged: filter = "All items"
    signal toggleMenu()
    signal dismiss()
    signal settings(string page)
    readonly property var items: tray?.systemTrayModel ?? null
    visible: !!items
    implicitHeight: stack.implicitHeight + 16

    // Keep labels short. The full native title stays available on hover and to screen readers.
    readonly property var captions: ({
        "org.kde.kdeconnect": "Connect", "org.kde.kscreen": "Displays",
        "keyboardindicator": "Lock Keys", "volume": "Sound", "notifications": "Alerts",
        "cameraindicator": "Camera", "manage-inputmethod": "Input", "dwellclicker": "Dwell",
        "devicenotifier": "Devices", "weather": "Weather", "networkmanagement": "Network",
        "clipboard": "Clipboard", "printmanager": "Printers", "keyboardlayout": "Layout",
        "battery": "Power", "brightness": "Light", "bluetooth": "Bluetooth", "mediacontroller": "Media"
    })
    readonly property var settingsPages: ({
        "keyboardindicator": "kcm_keyboard", "keyboardlayout": "kcm_keyboard",
        "manage-inputmethod": "kcm_virtualkeyboard", "dwellclicker": "kcm_access",
        "printmanager": "kcm_printer_manager"
    })

    function appName(m) {
        const id = String(m.Id || "")
        if (/^discord_status_icon_/.test(id)) return "Discord"
        if (id === "TelegramDesktop") return "Telegram"
        if (id === "firewall-applet") return "Firewall"
        if (id === "guake-indicator") return "Guake"
        return m.Title || m.ToolTipTitle || m.displayText || id || "App"
    }

    // Let Plasma finish deactivating this popup before handing focus to the tray.
    Timer {
        id: handoff
        interval: 180
        property QtObject target
        onTriggered: {
            if (target === shelf.tray && target) target.activated()
            else if (target) target.expanded = true
            target = null
        }
    }
    function openTray(target) {
        handoff.target = target
        dismiss()
        handoff.restart()
    }

    component TrayGrid: Grid {
        id: grid
        required property bool apps
        columns: Math.max(4, Math.min(8, shelf.trayColumns))
        width: stack.width
        visible: (apps ? shelf.filter !== "System tools" : shelf.showTools && shelf.filter !== "Apps")
                 && implicitHeight > 0
        Repeater {
            model: shelf.items
            delegate: TrayTile {
                id: tile
                required property var model
                required property int index
                readonly property bool notifier: model.itemType === "StatusNotifier"
                readonly property bool backgroundApp: model.itemType === "BackgroundApp"
                readonly property bool widget: model.itemType === "Plasmoid" && !!model.hasApplet
                readonly property string key: String(model.itemId || "").replace(/^org\.kde\.plasma\./, "")
                readonly property bool listed: model.effectiveStatus === PlasmaCore.Types.ActiveStatus
                                              || model.effectiveStatus === PlasmaCore.Types.PassiveStatus
                // Input-only widgets can change the layout or keyboard on activation.
                // Use settings for them and for inactive tools without a popup.
                readonly property string page: widget && (!listed || key === "keyboardlayout" || key === "manage-inputmethod")
                                              ? shelf.settingsPages[key] || "" : ""
                readonly property var nativeItem: !grid.apps && widget && listed ? model.applet : null
                app: grid.apps
                showLabel: shelf.showLabels
                width: Math.floor(grid.width / grid.columns)
                visible: app ? (notifier || backgroundApp) && listed : !!nativeItem || !!page
                text: !visible ? "" : notifier ? shelf.appName(model) : backgroundApp ? model.name || "App"
                      : (model.displayText || key) + (page ? " settings" : "")
                caption: !app && shelf.captions[key] ? shelf.captions[key] : text
                attention: model.status === PlasmaCore.Types.NeedsAttentionStatus
                image: {
                    if (!visible) return ""
                    if (notifier) {
                        if (attention && (model.AttentionIcon || model.AttentionIconName))
                            return model.AttentionIcon || model.AttentionIconName
                        return model.Icon || model.IconName || model.decoration
                    }
                    if (backgroundApp) return model.icon
                    if (page) {
                        if (key === "printmanager") return "printer-symbolic"
                        if (key === "dwellclicker") return "input-mouse"
                        if (key === "keyboardindicator") return "input-caps-on-symbolic"
                        if (key === "manage-inputmethod") return "input-keyboard-virtual-show-symbolic"
                        return "input-keyboard"
                    }
                    return nativeItem?.Plasmoid.icon || model.decoration
                }
                function position() {
                    return shelf.tray.popupPosition(tile, width / 2, height / 2)
                }
                onClicked: {
                    if (!shelf.tray || !visible) return
                    if (notifier) {
                        if (model.ItemIsMenu) menuRequested()
                        else shelf.tray.activate(model.DataEngineSource, position(), tile)
                    } else if (backgroundApp) {
                        let idx = shelf.items.index(index, 0)
                        while (idx.valid && idx.model.mapToSource) idx = idx.model.mapToSource(idx)
                        if (idx.valid && idx.model.openBackgroundApp) idx.model.openBackgroundApp(idx)
                    } else if (page) {
                        shelf.settings(page)
                    } else if (nativeItem) {
                        shelf.openTray(nativeItem)
                    }
                }
                onMenuRequested: {
                    if (!shelf.tray || !visible) return
                    if (notifier) shelf.tray.openContextMenu(model.DataEngineSource, position(), tile)
                    else if (nativeItem) shelf.tray.showPlasmoidMenu(nativeItem, 0, nativeItem.height)
                }
                onSecondaryRequested: {
                    if (shelf.tray && notifier) shelf.tray.secondaryActivate(model.DataEngineSource, position())
                }
            }
        }
    }

    Column {
        id: stack
        x: 9
        y: 8
        width: parent.width - 18
        spacing: 4
        T.Button {
            id: heading
            width: parent.width
            height: 28
            hoverEnabled: true
            Accessible.name: "System Tray options"
            objectName: "options-System Tray"
            background: Rectangle {
                color: heading.hovered || heading.visualFocus ? glass.hover : "transparent"
                radius: 9
            }
            contentItem: Item {
                Text {
                    x: 6
                    anchors.verticalCenter: parent.verticalCenter
                    text: "System Tray"
                    font.pixelSize: 14
                    font.weight: Font.DemiBold
                    color: glass.primary
                }
                Mark {
                    anchors.right: parent.right
                    anchors.rightMargin: 6
                    anchors.verticalCenter: parent.verticalCenter
                    glyph: "chevron"
                    rotation: shelf.expanded ? 90 : 0
                    width: 14
                    height: 14
                    ink: glass.secondary
                }
            }
            onClicked: shelf.toggleMenu()
        }
        Column {
            width: parent.width
            visible: shelf.expanded
            Repeater {
                model: shelf.showTools ? ["All items", "Apps", "System tools"] : ["Apps"]
                delegate: MenuChoice {
                    required property string modelData
                    selected: modelData === shelf.filter || !shelf.showTools
                    text: modelData
                    onClicked: shelf.filter = modelData
                }
            }
            MenuChoice {
                text: "Open Plasma tray…"
                Accessible.role: Accessible.Button
                onClicked: shelf.openTray(shelf.tray)
            }
        }
        TrayGrid { id: apps; apps: true }
        Rectangle {
            visible: apps.visible && tools.visible
            width: parent.width - 12
            x: 6
            height: 1
            color: glass.light ? "#30263a50" : "#23ffffff"
        }
        TrayGrid { id: tools; apps: false }
    }
}
