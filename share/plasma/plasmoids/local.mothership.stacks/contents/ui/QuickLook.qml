// SPDX-License-Identifier: GPL-3.0-only
import QtQuick
import QtCore
import org.kde.plasma.plasma5support as Support

// Keep the optional executable engine out of the fan's import dependencies.
Support.DataSource {
    engine: "executable"
    connectedSources: []
    signal finished()
    function start(path) {
        if (!/^file:(?:\/\/)?\/(?!\/)/.test(path) || connectedSources.length) return false
        // desktop.py validates local URLs and execs the viewer as a single
        // process. Never interpolate a raw filename into a shell command.
        const payload = encodeURIComponent(JSON.stringify([path])).replace(/[!'()*]/g,
            ch => "%" + ch.charCodeAt(0).toString(16))
        if (!/^[a-zA-Z0-9%_.~-]+$/.test(payload) || payload.length > 120000) return false
        const helper = StandardPaths.locate(StandardPaths.GenericDataLocation,
                                             "mothership-glass/desktop.py").toString()
        const localPath = /^file:(?:\/\/)?(\/(?!\/).+)$/.exec(helper)
        if (!localPath) return false
        const script = decodeURIComponent(localPath[1]).replace(/'/g, "'\\''")
        connectSource("/usr/bin/python3 -I '" + script + "' " + payload)
        return true
    }
    onNewData: (source, data) => {
        disconnectSource(source)
        finished()
    }
}
