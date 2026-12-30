// SPDX-License-Identifier: GPL-3.0-only
import QtQuick
import QtCore
import QtTest
import org.kde.notificationmanager as Notifications
import "../share/plasma/plasmoids/local.mothership.controlcenter/contents/ui" as Center

Item {
    width: 390; height: 800
    Notifications.Settings { id: check }
    Component { id: engine; Center.FocusController { automatic: false } }
    Component { id: menu; Center.FocusPicker { width: 380 } }
    TestCase {
        id: tests
        name: "Focus"
        when: windowShown
        property var controller
        function initTestCase() {
            // The test wrapper isolates both KConfig and the session bus.
            if (!String(StandardPaths.writableLocation(StandardPaths.GenericConfigLocation)).endsWith("/focus-sandbox"))
                skip("Run through test_stacks.py with isolated notification settings")
            controller = engine.createObject(parent)
        }
        function cleanup() {
            if (!controller) return
            controller.runningApps = []
            controller.choose(null)
            for (let i = controller.modes.length - 1; i >= 0; --i) controller.removeMode(i)
        }
        function mode(name, apps = []) {
            return {name, apps, silence: false, scheduled: false, days: 127, start: "09:00", end: "17:00", trigger: ""}
        }
        function test_defaults_and_edit() {
            const picker = createTemporaryObject(menu, parent, {controller})
            const work = controller.modes[0]
            compare(work.name, "Work")
            compare(work.days, 62)
            verify(!work.scheduled)
            const untouched = JSON.stringify(controller.modes[1])
            picker.edit(0)
            findChild(picker, "modeName").text = "Office"
            waitForRendering(picker)
            mouseClick(findChild(picker, "saveMode"))
            compare(controller.modes[0].name, "Office")
            compare(JSON.stringify(controller.modes[1]), untouched)
            verify(!!controller.saveMode(-1, mode("office")))
            picker.edit(-1)
            findChild(picker, "modeName").text = "Studio"
            waitForRendering(picker)
            mouseClick(findChild(picker, "saveMode"))
            compare(controller.modes[5].name, "Studio")
            controller.removeMode(5)
            compare(controller.modes.length, 5)
            tryVerify(() => {
                const copy = engine.createObject(parent)
                const saved = copy.modes[0].name === "Office"
                copy.destroy()
                return saved
            })
        }
        function test_focus_assistant() {
            compare(controller.saveMode(-1, mode("Office")), "")
            const started = JSON.parse(controller.computerAction("focus", "office", ""))
            compare(started.current, "Office")
            verify(controller.quiet)
            compare(controller.computerAction("focus", "other", ""), "Unknown Focus mode.")
            compare(JSON.parse(controller.computerAction("focus", "off", "")).current, "off")
            verify(!controller.quiet)
            compare(controller.computerAction("execute", "", ""), "Unsupported action.")
            verify(Array.isArray(JSON.parse(controller.computerAction("windows", "", ""))))
        }
        function test_modes() {
            const f = Notifications.Settings.ShowPopupsInDoNotDisturbMode
            check.load()
            const before = check.doNotDisturbPopupWhitelistedApplications.slice().sort()
            const app = "org.example.Calendar"
            const flags = check.applicationBehavior(app)
            compare(controller.saveMode(-1, mode("Work", [app])), "")
            const personal = mode("Personal", [app])
            personal.silence = true
            compare(controller.saveMode(-1, personal), "")
            controller.choose(controller.modes[0])
            verify(controller.quiet)
            check.load()
            compare(check.applicationBehavior(app), flags | f)
            compare(check.doNotDisturbPopupWhitelistedApplications, [app])
            controller.choose(controller.modes[1])
            check.load()
            compare(check.applicationBehavior(app), flags)
            compare(controller.active.name, "Personal")
            controller.choose(null)
            check.load()
            compare(check.doNotDisturbPopupWhitelistedApplications.slice().sort(), before)
            verify(!controller.quiet)
            controller.oneHour()
            verify(Math.abs(controller.until - controller.now - 3600000) < 50)
            controller.choose(null)
            const end = Date.now() + 30000
            controller.choose(controller.modes[0], end)
            controller.tick(end)
            verify(!controller.active && !controller.quiet)
        }
        function test_schedule() {
            const sleep = mode("Sleep")
            sleep.scheduled = true
            sleep.start = "22:00"
            sleep.end = "07:00"
            sleep.days = 1 << 5
            const friday = new Date(2030, 0, 4, 23).getTime()
            controller.tick(friday - 7200000)
            compare(controller.saveMode(-1, sleep), "")
            verify(!controller.active)
            controller.tick(friday)
            compare(controller.active.name, "Sleep")
            controller.tick(friday + 3600000)
            verify(controller.quiet)
            controller.tick(friday + 8 * 3600000)
            verify(!controller.quiet)
            controller.tick(friday + 24 * 3600000)
            verify(!controller.active)
            sleep.end = "25:00"
            verify(!!controller.saveMode(0, sleep))
        }
        function test_windows() {
            const work = mode("Work")
            work.trigger = "editor"
            controller.saveMode(-1, work)
            controller.runningApps = ["editor"]
            controller.tick(Date.now())
            compare(controller.active.name, "Work")
            controller.choose(null)
            controller.tick(Date.now())
            verify(!controller.active)
            controller.runningApps = []
            controller.tick(Date.now())
            controller.runningApps = ["editor"]
            controller.tick(Date.now())
            compare(controller.active.name, "Work")
            controller.runningApps = []
            controller.tick(Date.now())
            verify(!controller.active)
        }
    }
}
