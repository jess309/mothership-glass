// SPDX-License-Identifier: GPL-3.0-only
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import QtQuick.Templates as T
import org.kde.plasma.private.volume as Audio
import org.kde.plasma.private.brightnesscontrolplugin as Display
import org.kde.plasma.private.mpris as Mpris
import org.kde.plasma.networkmanagement as Network
import org.kde.bluezqt as Bluez
import org.kde.kcmutils as KCM

Item {
    id: panel
    GlassPalette { id: glass }
    signal dismiss()
    property var tray: null
    property int trayColumns: 6
    property bool showLabels: true
    property bool showMedia: true
    property bool showTools: true
    property bool popupOpen: visible
    implicitWidth: 386
    implicitHeight: Math.min(content.implicitHeight + 4, Math.max(280, Screen.desktopAvailableHeight - 94))
    Layout.minimumWidth: 362
    Layout.preferredWidth: implicitWidth
    Layout.minimumHeight: implicitHeight
    Layout.preferredHeight: implicitHeight
    Layout.maximumWidth: 500
    Layout.maximumHeight: Math.max(implicitHeight, 340)

    readonly property var audioOut: Audio.Server.defaultSink ?? Audio.PreferredDevice.sink
    readonly property var microphone: Audio.Server.defaultSource ?? Audio.PreferredDevice.source
    readonly property var player: players.currentPlayer
    readonly property bool isPlaying: !!player && player.playbackStatus === Mpris.PlaybackStatus.Playing
    readonly property bool wifi: devices.wirelessDeviceAvailable && connections.wirelessEnabled && connections.wirelessHwEnabled
    readonly property bool bluetooth: Bluez.Manager.bluetoothOperational
    readonly property int pairedCount: Bluez.Manager.connectedDevices.length
    property bool confirmDisconnect: false
    property string openMenu: ""
    function toggleMenu(name) {
        openMenu = openMenu === name ? "" : name
    }
    Shortcut {
        sequence: "Escape"
        enabled: panel.popupOpen && panel.openMenu !== ""
        onActivated: panel.openMenu = ""
    }
    required property FocusController focusModes
    readonly property string networks: netState.activeConnections.replace(/<[^>]*>/g, " ").replace(/\s+/g," ").trim()

    Network.AvailableDevices { id: devices }
    Network.EnabledConnections { id: connections }
    Network.NetworkStatus { id: netState }
    Network.Handler { id: network }
    Network.AppletProxyModel { id: profiles; sourceModel: Network.NetworkModel {} }
    Display.ScreenBrightnessControl { id: brightness; isSilent: true }
    Mpris.Mpris2Model { id: players }

    Timer { id: cancelTimer; interval: 6500; onTriggered: panel.confirmDisconnect = false }
    onPopupOpenChanged: {
        openMenu = ""
        cancelTimer.stop()
        confirmDisconnect = false
        if (popupOpen) {
            focusModes.refresh()
            scroller.contentY = 0
        }
    }
    onBluetoothChanged: confirmDisconnect = false

    function settings(page) {
        KCM.KCMLauncher.openSystemSettings(page)
        dismiss()
    }
    function toggleBluetooth() {
        if (bluetooth) {
            if (!confirmDisconnect) {
                confirmDisconnect = true
                cancelTimer.restart()
                return
            }
            Bluez.Manager.bluetoothBlocked = true
        } else {
            Bluez.Manager.bluetoothBlocked = false
            for (let adapter of Bluez.Manager.adapters) {
                if (!adapter.powered) adapter.powered = true
            }
        }
        confirmDisconnect = false
    }

    Flickable {
        id: scroller
        anchors.fill: parent
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        contentHeight: content.implicitHeight + 4
        contentWidth: width
        interactive: contentHeight > height
        flickableDirection: Flickable.VerticalFlick

        Column {
            id: content
            x: 2
            width: scroller.width - 4
            spacing: 10

            Item {
                width: parent.width
                height: 37
                Text {
                    x: 5
                    anchors.verticalCenter: parent.verticalCenter
                    text: "Control Center"
                    font.pixelSize: 19
                    font.weight: Font.DemiBold
                    color: glass.primary
                }
                IconButton {
                    anchors.right: parent.right
                    anchors.verticalCenter: parent.verticalCenter
                    text: "System Settings"
                    glyph: "settings"
                    base: "#1dffffff"
                    onClicked: panel.settings("kcm_landingpage")
                }
            }

            Row {
                id: groups
                width: parent.width
                height: 165
                spacing: 10

                Surface {
                    width: Math.floor((groups.width - groups.spacing) * 0.515)
                    height: parent.height
                    Column {
                        anchors.fill: parent
                        anchors.margins: 6
                        SwitchRow {
                            width: parent.width
                            height: 51
                            title: "Wi-Fi"
                            glyph: "wifi"
                            available: devices.wirelessDeviceAvailable && connections.wirelessHwEnabled && connections.networkingEnabled
                            active: panel.wifi
                            detail: !devices.wirelessDeviceAvailable ? "Unavailable" : !available ? "Disabled" : active ? "On" : "Off"
                            actionLabel: available ? (active ? "Turn off Wi-Fi" : "Turn on Wi-Fi") : "Wi-Fi options"
                            onToggled: network.enableWireless(!active)
                            expanded: panel.openMenu === "wifi"
                            onSettings: panel.toggleMenu("wifi")
                        }
                        SwitchRow {
                            width: parent.width
                            height: 51
                            title: panel.confirmDisconnect ? "Turn off?" : "Bluetooth"
                            glyph: "bluetooth"
                            available: Bluez.Manager.operational
                            active: panel.bluetooth
                            tint: panel.confirmDisconnect ? "#d64b4b" : "#1385ff"
                            detail: panel.confirmDisconnect ? "Tap to confirm" : !available ? "Unavailable" :
                                    active ? (panel.pairedCount > 0 ? panel.pairedCount + " connected" : "On") : "Off"
                            actionLabel: panel.confirmDisconnect ? "Confirm Bluetooth disconnect" : "Bluetooth"
                            onToggled: panel.toggleBluetooth()
                            expanded: panel.openMenu === "bluetooth"
                            onSettings: panel.toggleMenu("bluetooth")
                        }
                        SwitchRow {
                            width: parent.width
                            height: 51
                            title: "Network"
                            glyph: "network"
                            tint: "#13ae82"
                            active: connections.networkingEnabled && panel.networks.length > 0
                            detail: active ? panel.networks : "Connections"
                            expanded: panel.openMenu === "network"
                            onToggled: panel.toggleMenu("network")
                            onSettings: panel.toggleMenu("network")
                        }
                    }
                }

                Column {
                    width: groups.width - groups.spacing - groups.children[0].width
                    height: groups.height
                    spacing: 9
                    Surface {
                        width: parent.width
                        height: 78
                        SwitchRow {
                            anchors.fill: parent
                            anchors.margins: 6
                            title: "Focus"
                            glyph: "focus"
                            tint: "#8961e9"
                            active: panel.focusModes.quiet || panel.focusModes.inhibited
                            detail: panel.focusModes.active?.name || (panel.focusModes.quiet
                                    ? "Until " + Qt.formatTime(new Date(panel.focusModes.until), "HH:mm")
                                    : panel.focusModes.inhibited ? "App active" : "Off")
                            actionLabel: active ? "Turn off Focus" : "Silence notifications for one hour"
                            onToggled: {
                                if (panel.focusModes.quiet) panel.focusModes.choose(null)
                                else if (panel.focusModes.inhibited) panel.openMenu = "focus"
                                else panel.focusModes.oneHour()
                            }
                            expanded: panel.openMenu === "focus"
                            onSettings: panel.toggleMenu("focus")
                        }
                    }
                    Surface {
                        width: parent.width
                        height: 78
                        SwitchRow {
                            anchors.fill: parent
                            anchors.margins: 6
                            title: "Microphone"
                            glyph: active ? "micOff" : "mic"
                            tint: "#df574f"
                            active: !!panel.microphone && panel.microphone.muted
                            available: !!panel.microphone
                            detail: !available ? "No input" : active ? "Muted" : "Unmuted"
                            onToggled: panel.microphone.muted = !panel.microphone.muted
                            expanded: panel.openMenu === "mic"
                            onSettings: panel.toggleMenu("mic")
                        }
                    }
                }
            }

            NetworkPicker {
                width: parent.width
                visible: panel.openMenu === "network" || panel.openMenu === "wifi"
                wireless: panel.openMenu === "wifi"
                powered: wireless ? panel.wifi : connections.networkingEnabled
                handler: network
                connections: profiles
                onSettings: panel.settings("kcm_networkmanagement")
            }
            BluetoothPicker {
                width: parent.width
                visible: panel.openMenu === "bluetooth"
                powered: panel.bluetooth
                devices: Array.from(Bluez.Manager.devices).filter(d => d.paired && !d.blocked)
                onSettings: panel.settings("kcm_bluetooth")
            }
            OutputPicker {
                width: parent.width
                visible: panel.openMenu === "mic"
                input: true
                devices: Audio.SourceModel {}
                unavailable: Audio.Port.Unavailable
                current: panel.microphone
                onSettings: panel.settings("kcm_pulseaudio")
            }
            FocusPicker {
                width: parent.width
                visible: panel.openMenu === "focus"
                controller: panel.focusModes
                onSettings: panel.settings("kcm_notifications")
            }

            component DisplayRow: Column {
                id: monitor
                required property string identifier
                required property string label
                required property real maximum
                required property real current
                width: content.width
                spacing: 6
                Level {
                    id: light
                    width: parent.width
                    glyph: "sun"
                    title: monitor.label
                    available: monitor.identifier.length > 0 && monitor.maximum > 0
                    actionLabel: "Display options"
                    fraction: available ? monitor.current / monitor.maximum : 0
                    hint: available ? Math.round(fraction * 100) + "%" : "Options"
                    expanded: panel.openMenu === "display-" + monitor.identifier
                    onMoved: amount => {
                        if (available) brightness.setBrightness(monitor.identifier, Math.max(1, Math.round(amount * monitor.maximum)))
                    }
                    onIconClicked: settings()
                    onSettings: panel.toggleMenu("display-" + monitor.identifier)
                }
                DisplayPicker {
                    width: parent.width
                    visible: light.expanded
                    available: light.available
                    fraction: light.fraction
                    onMoved: amount => light.moved(amount)
                    onSettings: page => panel.settings(page)
                }
            }
            Repeater {
                id: monitors
                model: brightness.displays
                delegate: DisplayRow {
                    required property var model
                    required property int index
                    identifier: model.displayName ?? model.name ?? model.display ?? ""
                    maximum: Number(model.maxBrightness ?? model.brightnessMax ?? model.max ?? 0)
                    current: Number(model.brightness ?? 0)
                    label: monitors.count === 1 ? "Display" : (model.label || "Display " + (index + 1))
                }
            }
            DisplayRow {
                visible: monitors.count === 0
                identifier: ""
                label: "Display"
                maximum: 0
                current: 0
            }
            Level {
                id: sound
                width: parent.width
                title: outputs.visible ? "Output" : "Sound"
                expanded: outputs.visible
                readonly property bool muted: !!panel.audioOut && panel.audioOut.muted
                glyph: muted || fraction <= 0 ? "mute" : "volume"
                actionLabel: !panel.audioOut ? "Output options" : muted ? "Unmute sound" : "Mute sound"
                available: !!panel.audioOut && panel.audioOut.volumeWritable
                fraction: panel.audioOut && !muted ? panel.audioOut.volume / 65536 : 0
                hint: !panel.audioOut ? "Output options" : muted ? "Muted" :
                      (panel.audioOut.description || "Output") + "  ·  " + Math.round(fraction * 100) + "%"
                onMoved: amount => {
                    if (!panel.audioOut) return
                    panel.audioOut.volume = Math.round(amount * 65536)
                    if (amount > 0 && muted) panel.audioOut.muted = false
                }
                onIconClicked: {
                    if (panel.audioOut) panel.audioOut.muted = !muted
                    else panel.toggleMenu("sound")
                }
                onSettings: panel.toggleMenu("sound")
            }
            OutputPicker {
                id: outputs
                width: parent.width
                visible: panel.openMenu === "sound"
                devices: Audio.SinkModel {}
                unavailable: Audio.Port.Unavailable
                current: panel.audioOut
                onSettings: panel.settings("kcm_pulseaudio")
            }

            Surface {
                id: music
                visible: panel.showMedia
                width: parent.width
                height: 76
                Rectangle {
                    id: artwork
                    width: 50
                    height: width
                    anchors.left: parent.left
                    anchors.leftMargin: 13
                    anchors.verticalCenter: parent.verticalCenter
                    radius: 11
                    gradient: Gradient {
                        GradientStop { position: 0; color: "#ff7391" }
                        GradientStop { position: 1; color: "#d8275c" }
                    }
                    Mark { anchors.centerIn: parent; glyph: "music"; width: 26; height: 26 }
                    Image {
                        anchors.fill: parent
                        asynchronous: true
                        sourceSize: Qt.size(100,100)
                        fillMode: Image.PreserveAspectCrop
                        clip: true
                        source: panel.player && /^file:\/{3}/.test(String(panel.player.artUrl)) ? panel.player.artUrl : ""
                    }
                }
                T.Button {
                    id: track
                    anchors.left: artwork.right
                    anchors.leftMargin: 9
                    anchors.right: transport.left
                    anchors.verticalCenter: parent.verticalCenter
                    height: 50
                    enabled: !!panel.player && panel.player.canRaise
                    Accessible.name: song.text
                    hoverEnabled: true
                    background: Rectangle {
                        color: track.hovered || track.visualFocus ? "#18ffffff" : "transparent"
                        radius: 8
                    }
                    contentItem: Item {
                        Column {
                            width: parent.width - 4
                            anchors.centerIn: parent
                            spacing: 2
                            Text {
                                id: song
                                width: parent.width
                                text: panel.player ? panel.player.track || panel.player.identity : "Not Playing"
                                textFormat: Text.PlainText
                                font.pixelSize: 14
                                font.weight: Font.DemiBold
                                elide: Text.ElideRight
                                color: glass.primary
                            }
                            Text {
                                width: parent.width
                                text: panel.player ? panel.player.artist || panel.player.identity : ""
                                textFormat: Text.PlainText
                                font.pixelSize: 12
                                color: glass.secondary
                                elide: Text.ElideRight
                                visible: text.length > 0
                            }
                        }
                    }
                    onClicked: {
                        panel.player.Raise()
                        panel.dismiss()
                    }
                }
                Row {
                    id: transport
                    anchors.right: parent.right
                    anchors.rightMargin: 9
                    anchors.verticalCenter: parent.verticalCenter
                    IconButton {
                        glyph: "previous"
                        text: "Previous track"
                        enabled: !!panel.player && panel.player.canGoPrevious
                        onClicked: panel.player.Previous()
                    }
                    IconButton {
                        glyph: panel.isPlaying ? "pause" : "play"
                        glyphSize: 23
                        text: panel.isPlaying ? "Pause" : "Play"
                        enabled: !!panel.player && (panel.isPlaying ? panel.player.canPause : panel.player.canPlay)
                        onClicked: panel.player.PlayPause()
                    }
                    IconButton {
                        glyph: "next"
                        text: "Next track"
                        enabled: !!panel.player && panel.player.canGoNext
                        onClicked: panel.player.Next()
                    }
                }
            }

            TrayShelf {
                width: parent.width
                expanded: panel.openMenu === "tray"
                onToggleMenu: panel.toggleMenu("tray")
                tray: panel.tray
                trayColumns: panel.trayColumns
                showLabels: panel.showLabels
                showTools: panel.showTools
                onDismiss: panel.dismiss()
                onSettings: page => panel.settings(page)
            }
        }
    }
}
