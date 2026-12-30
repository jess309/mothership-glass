// SPDX-License-Identifier: GPL-3.0-only
import QtQuick
import QtCore
import org.kde.notificationmanager as Notifications
import org.kde.taskmanager as Tasks

// The applet owns this controller even while its popup is closed.
Item {
    id: controller
    visible: false
    Settings {
        id: store
        location: StandardPaths.writableLocation(StandardPaths.GenericConfigLocation) + "/mothership-focus.ini"
        property string profiles: ""
        property string session: ""
        property double skipUntil: 0
    }
    Notifications.Settings {
        id: alerts
        live: true
        onSettingsChanged: controller.until = Number(notificationsInhibitedUntil)
    }
    Tasks.TasksModel { id: windows; groupMode: Tasks.TasksModel.GroupDisabled }
    // Let the panel that owns the active Focus session apply changes. Never
    // evaluate assistant text or persist a command past this desktop login.
    Settings {
        id: requests
        location: StandardPaths.writableLocation(StandardPaths.RuntimeLocation) + "/mothership-controls.ini"
    }
    function computerAction(action, target, text) {
        if (action === "focus") {
            if (target) {
                const mode = modes.find(m => m.name.toLowerCase() === target.toLowerCase())
                if (target.toLowerCase() === "off") choose(null)
                else if (mode) choose(mode)
                else return "Unknown Focus mode."
            }
            return JSON.stringify({current: active?.name || (quiet ? "Do Not Disturb" : "off"),
                                   modes: modes.map(m => m.name)})
        }
        if (action !== "windows" && action !== "window") return "Unsupported action."
        const rows = []
        for (let i = 0; i < windows.count; ++i) {
            const idx = windows.makeModelIndex(i)
            const get = role => windows.data(idx, role)
            const t = Tasks.AbstractTasksModel
            if (!get(t.IsWindow)) continue
            const id = String(get(t.WinIdList)?.[0] || "")
            if (!id) continue
            const mini = !!get(t.IsMinimized), maxi = !!get(t.IsMaximized)
            rows.push({id, app: get(t.AppName), minimized: mini, maximized: maxi})
            if (action !== "window" || id !== target) continue
            if (text === "activate") windows.requestActivate(idx)
            else if (text === "minimize") {
                if (!mini) windows.requestToggleMinimized(idx)
            } else if (text === "maximize" || text === "restore") {
                if (mini) windows.requestActivate(idx)
                if (maxi !== (text === "maximize")) windows.requestToggleMaximized(idx)
            } else return "Unsupported window operation."
            return "Window request delivered. Check windows to verify."
        }
        return action === "windows" ? JSON.stringify(rows) : "Window unavailable."
    }
    function checkRequest() {
        requests.sync()
        const job = decode(requests.value("request", ""), null)
        if (!job || typeof job.id !== "string" || job.id === requests.value("token", "")) return
        if (!Number.isFinite(job.expires) || job.expires < Date.now() || job.expires > Date.now() + 5000) return
        if (typeof job.target !== "string" || typeof job.text !== "string") return
        requests.setValue("result", computerAction(job.action, job.target, job.text))
        requests.setValue("token", job.id)
        requests.sync()
    }
    Timer { running: controller.automatic; repeat: true; interval: 800; onTriggered: controller.checkRequest() }
    readonly property var modes: decode(store.profiles, [])
    readonly property var active: decode(store.session, null)
    readonly property var applications: alerts.knownApplications.filter(id => !id.startsWith("@")).sort()
    readonly property bool inhibited: alerts.notificationsInhibitedByApplication
    readonly property bool quiet: until > now
    readonly property int exception: Notifications.Settings.ShowPopupsInDoNotDisturbMode
    readonly property int everyDay: 127
    property double until: NaN
    property double now: Date.now()
    property bool automatic: true
    property var runningApps: []
    property var skippedApps: []

    function decode(text, fallback) {
        if (!text) return fallback
        try { return JSON.parse(text) } catch (error) { return fallback }
    }
    function defaults() {
        const calendars = applications.filter(id => /(^|\.)(kalendar|merkuro.calendar|korganizer|calendar|korgac)$/i.test(id))
        return ["Work", "Personal", "Sleep", "Gaming", "Reading"].map(name => ({
            name, apps: name === "Work" ? calendars : [], silence: false, trigger: "",
            start: name === "Sleep" ? "22:00" : "09:00", end: name === "Sleep" ? "07:00" : "17:00",
            days: name === "Work" ? 62 : everyDay, scheduled: false
        }))
    }
    function validTime(value) {
        return /^([01]\d|2[0-3]):[0-5]\d$/.test(value)
    }
    function saveMode(index, draft) {
        const mode = Object.assign({}, draft, {name: draft.name.trim(), apps: Array.from(new Set(draft.apps))})
        if (!mode.name || modes.some((m, i) => i !== index && m.name.toLowerCase() === mode.name.toLowerCase()))
            return "Choose a unique name."
        if (mode.scheduled && (!validTime(mode.start) || !validTime(mode.end) || mode.start === mode.end || !mode.days))
            return "Choose days and two different times in 24-hour format."
        const next = modes.slice()
        const previous = next[index]
        next[index < 0 ? next.length : index] = mode
        store.profiles = JSON.stringify(next)
        if (previous && active?.name === previous.name) {
            if (active.source === "manual") activate(mode, "manual", active.until)
            else stop()
        }
        tick(now)
        return ""
    }
    function removeMode(index) {
        if (!modes[index]) return
        if (active?.name === modes[index].name) stop()
        store.profiles = JSON.stringify(modes.filter((m, i) => i !== index))
        tick(now)
    }

    // For overnight schedules the day belongs to the start, even after midnight.
    function scheduleEnd(mode, at) {
        if (!mode.scheduled) return 0
        const date = new Date(at)
        const time = Qt.formatTime(date, "HH:mm")
        const overnight = mode.end < mode.start
        if (overnight ? time < mode.start && time >= mode.end
                      : time < mode.start || time >= mode.end) return 0
        const day = (date.getDay() + (overnight && time < mode.end ? 6 : 0)) % 7
        if (!(mode.days & (1 << day))) return 0
        if (overnight && time >= mode.start) date.setDate(date.getDate() + 1)
        const parts = mode.end.split(":")
        date.setHours(Number(parts[0]), Number(parts[1]), 0, 0)
        return date.getTime()
    }
    function scanWindows() {
        const apps = new Set()
        for (let i = 0; i < windows.count; ++i) {
            const idx = windows.makeModelIndex(i)
            if (!windows.data(idx, Tasks.AbstractTasksModel.IsWindow)) continue
            const id = windows.data(idx, Tasks.AbstractTasksModel.AppId)
            if (id) apps.add(id.replace(/\.desktop$/, ""))
        }
        runningApps = Array.from(apps).sort()
    }
    function skipCurrent() {
        store.skipUntil = modes.reduce((end, m) => Math.max(end, scheduleEnd(m, now)), 0)
        skippedApps = runningApps.slice()
    }
    function tick(at) {
        now = at
        if (automatic && modes.some(m => !!m.trigger)) scanWindows()
        skippedApps = skippedApps.filter(id => runningApps.includes(id))
        if (active) {
            // A change from Plasma's own DND control takes precedence.
            if (until !== active.until) {
                skipCurrent()
                stop()
                return
            }
            if (at >= active.until || (active.source === "window" && !runningApps.includes(active.trigger))
                    || (active.source === "time" && scheduleEnd(active, at) !== active.until)) stop()
            else return
        }
        if (quiet || inhibited) return
        const app = modes.find(m => m.trigger && runningApps.includes(m.trigger) && !skippedApps.includes(m.trigger))
        if (app) { activate(app, "window"); return }
        const scheduled = at >= store.skipUntil && modes.find(m => scheduleEnd(m, at) > at)
        if (scheduled) activate(scheduled, "time", scheduleEnd(scheduled, at))
    }
    function commitAlerts() {
        alerts.save()
        until = Number(alerts.notificationsInhibitedUntil)
    }
    function setException(id, enabled) {
        const flags = alerts.applicationBehavior(id)
        alerts.setApplicationBehavior(id, enabled ? flags | exception : flags & ~exception)
    }
    function activate(mode, source, deadline = new Date(2099, 0, 1).getTime()) {
        if (active) stop()
        const before = alerts.doNotDisturbPopupWhitelistedApplications
        const changes = []
        const ids = new Set(before.concat(mode.apps, mode.silence ? applications : []))
        for (const id of ids) {
            const allow = mode.apps.includes(id) !== mode.silence
            if (allow !== before.includes(id)) changes.push({id, allow})
        }
        // Record only the exception bits we change, before writing to Plasma.
        store.session = JSON.stringify(Object.assign({}, mode, {source, until: deadline, changes}))
        store.sync()
        for (const change of changes) setException(change.id, change.allow)
        alerts.notificationsInhibitedUntil = new Date(deadline)
        commitAlerts()
    }
    function stop() {
        if (!active) return
        for (const change of active.changes) setException(change.id, !change.allow)
        if (until === active.until) alerts.notificationsInhibitedUntil = undefined
        commitAlerts()
        store.session = ""
        store.sync()
    }
    function choose(mode, deadline) {
        now = Date.now()
        skipCurrent()
        if (mode) activate(mode, "manual", deadline)
        else {
            stop()
            alerts.notificationsInhibitedUntil = deadline ? new Date(deadline) : undefined
            commitAlerts()
        }
    }
    function oneHour() { choose(null, Date.now() + 3600000) }
    function refresh() {
        alerts.load()
        until = Number(alerts.notificationsInhibitedUntil)
        tick(Date.now())
    }

    Timer {
        running: controller.automatic
        repeat: true
        interval: 10000
        onTriggered: controller.tick(Date.now())
    }
    Component.onCompleted: {
        if (!store.profiles) store.profiles = JSON.stringify(defaults())
        if (automatic) refresh()
    }
    Component.onDestruction: stop()
}
