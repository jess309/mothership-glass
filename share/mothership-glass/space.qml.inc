    readonly property var iconView: folderViewLayer?.view ?? null

    Plasma5Support.DataSource {
        id: launcher
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {
            disconnectSource(sourceName)
        }
    }
    Shortcut {
        sequence: "Space"
        Component.onCompleted: if (root.isContainment) console.log("Desktop Quick Look binding loaded")
        property bool confirmed: false
        context: Qt.WindowShortcut
        autoRepeat: false
        enabled: root.isContainment && root.isFolder
            && root.iconView?.view?.activeFocus === true
            && !root.iconView.editor?.targetItem
            && root.iconView.searchString.length === 0
            && root.iconView.model.selectionCount > 0
        onActivated: {
            if (!confirmed) { console.log("Desktop Quick Look first activation"); confirmed = true }
            const model = root.iconView.model
            const urls = []
            for (let i = 0; i < model.rowCount(); ++i) {
                if (!model.isSelected(i)) continue
                const url = model.data(model.index(i, 0), Qt.UserRole + 6).toString()
                if (url.startsWith("file:/") || url.startsWith("desktop:/")) urls.push(url)
            }
            if (!urls.length) return
            const payload = encodeURIComponent(JSON.stringify(urls)).replace(/[!'()*]/g, ch => "%" + ch.charCodeAt(0).toString(16))
            if (/^[a-zA-Z0-9%_.~-]+$/.test(payload) && payload.length < 120000)
                launcher.connectSource("/usr/bin/python3 -I /usr/share/mothership-glass/desktop.py " + payload)
        }
    }
