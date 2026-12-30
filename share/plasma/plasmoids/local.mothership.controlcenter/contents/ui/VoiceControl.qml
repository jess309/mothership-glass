// SPDX-License-Identifier: GPL-3.0-only
import QtQuick
import QtCore
import org.kde.plasma.plasma5support as Support

Support.DataSource {
    id: helper
    engine: "executable"
    connectedSources: []
    property bool active: false
    property string state: "checking"
    property string error: ""
    property string changing: ""
    property string queued: ""
    readonly property bool busy: connectedSources.length > 0
    function request(op) {
        if (!["on", "off", "status"].includes(op)) return
        if (busy) {
            if (!changing && op !== "status") queued = op
            return
        }
        const url = StandardPaths.locate(StandardPaths.GenericDataLocation,
                                         "mothership-glass/settings/wake_control.py").toString()
        const local = /^file:(?:\/\/)?(\/(?!\/).+)$/.exec(url)
        if (!local) { state = "setup"; return }
        const script = decodeURIComponent(local[1]).replace(/'/g, "'\\''")
        if (op !== "status") {
            changing = op
            error = ""
        }
        connectSource("/usr/bin/python3 -I -B '" + script + "' " + op)
    }
    onNewData: (source, data) => {
        disconnectSource(source)
        changing = ""
        try {
            const value = JSON.parse(data.stdout)
            active = !!value.on
            state = value.state
            if (state === "setup" || state === "failed") error = state
            else if (state === "listening") error = ""
        } catch (e) { state = "failed" }
        if (queued) {
            const next = queued
            queued = ""
            Qt.callLater(request, next)
        }
    }
}
