// SPDX-License-Identifier: GPL-3.0-only
pragma ComponentBehavior: Bound
import QtQuick
import QtCore
import Qt.labs.folderlistmodel
import org.kde.plasma.core as PlasmaCore
import org.kde.kirigami as K
import "Files.js" as Files

Item {
    id: button
    readonly property url downloads: StandardPaths.writableLocation(StandardPaths.DownloadLocation)
    readonly property real available: Math.max(88, Screen.desktopAvailableHeight - height - 48)
    readonly property int limit: Math.min(8, Math.floor((available - 22) / 66) - 1)
    onLimitChanged: if (popup?.visible) Qt.callLater(updateRows)
    activeFocusOnTab: true
    Accessible.role: Accessible.Button
    Accessible.name: "Downloads"
    Accessible.onPressAction: toggle()
    Keys.onSpacePressed: toggle()
    Keys.onReturnPressed: toggle()
    Keys.onEnterPressed: toggle()
    Keys.onEscapePressed: popup.visible = false

    // A native Wayland popup loses its grab when the viewer takes focus.
    // Close it deliberately and restore by URL, even if a new download arrived.
    property real waveScale: 0
    property string previewPath: ""
    Loader {
        id: viewer
        source: "QuickLook.qml"
    }
    Connections {
        target: viewer.item
        function onFinished() {
            if (!button.previewPath) return
            button.updateRows()
            popup.visible = true
            button.previewPath = ""
        }
    }
    function toggle() {
        previewPath = ""
        if (!popup.visible) {
            updateRows()
            popup.visible = true
        } else popup.visible = false
    }
    function updateRows() {
        let items = []
        for (let i=0; i<folder.count && items.length<button.limit; i++) {
            const name = folder.get(i, "fileName")
            if (!name || /\.(part|crdownload|download|tmp)$/i.test(name)) continue
            const type = Files.kind(name, folder.get(i, "fileIsDir"))
            items.push({name, path: folder.get(i, "fileUrl"), icon: Files.icon(type),
                image: Files.preview(name,type)})
        }
        items.push({name: items.length ? "Open Downloads" : "Open Downloads folder",
                    icon: "folder-downloads", path: button.downloads, openFolder: true, image: false})
        fan.rows = items
    }
    FolderListModel {
        id: folder
        folder: button.downloads
        sortField: FolderListModel.Time
        showDirsFirst: false
        showHidden: false
        onStatusChanged: if (popup.visible) Qt.callLater(button.updateRows)
        onCountChanged: if (popup.visible) Qt.callLater(button.updateRows)
    }
    Connections {
        target: folder
        function onDataChanged() { if (popup.visible) Qt.callLater(button.updateRows) }
        function onModelReset() { if (popup.visible) Qt.callLater(button.updateRows) }
        function onLayoutChanged() { if (popup.visible) Qt.callLater(button.updateRows) }
    }
    Rectangle {
        x: -4; width: 1; height: parent.height * 0.65
        anchors.verticalCenter: parent.verticalCenter
        color: "#68ffffff"
    }
    K.Icon {
        source: "folder-downloads"
        width: Math.min(button.width, button.height)
        height: width
        anchors.centerIn: parent
        scale: button.activeFocus || popup.visible ? 1.08 : button.waveScale || (mouse.containsMouse ? 1.08 : 1)
        Behavior on scale { NumberAnimation { duration: 130; easing.type: Easing.OutQuad } }
    }
    MouseArea {
        id: mouse
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        property bool wasOpen
        onPressed: wasOpen = popup.visible
        onClicked: if (wasOpen) popup.visible = false; else button.toggle()
    }
    PlasmaCore.Dialog {
        id: popup
        visible: false
        visualParent: button
        transientParent: button.Window.window
        location: PlasmaCore.Types.BottomEdge
        type: PlasmaCore.Dialog.PopupMenu
        // Keep this a native popup. KWin Glass can blur the entire surface of
        // a regular Wayland dialog even when Plasma draws no background.
        flags: Qt.Popup | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint
        color: "transparent"
        hideOnWindowDeactivate: true
        backgroundHints: PlasmaCore.Dialog.NoBackground
        onVisibleChanged: if (visible) {
            fan.reveal(button.previewPath)
            popup.requestActivate()
        } else fan.shown = false
        mainItem: Fan {
            id: fan
            onPreviewRequested: path => {
                if (!viewer.item || !viewer.item.start(path)) return
                button.previewPath = path
                popup.visible = false
            }
            onChosen: entry => {
                popup.visible = false
                Qt.openUrlExternally(entry.path)
            }
            onDismiss: popup.visible = false
        }
    }
}
