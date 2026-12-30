// SPDX-License-Identifier: GPL-3.0-only
pragma ComponentBehavior: Bound
import QtQuick
import QtTest
import "../share/plasma/plasmoids/local.mothership.stacks/contents/ui" as Stacks
import "../share/plasma/plasmoids/local.mothership.stacks/contents/ui/Files.js" as Files

Item {
    id: scene
    width: 860; height: 520
    readonly property var sample: ({name: "File #1.txt", path: Qt.url("file:///tmp/File%20%231.txt"), icon: "text-x-generic"})
    Stacks.FanRow {
        id: sampleRow
        width: 270; y: 160
        entry: scene.sample
        desktop: false
        highlighted: false
        angle: 0
    }
    SignalSpy { id: clicks; target: sampleRow; signalName: "chosen" }
    SignalSpy { id: drags; target: sampleRow; signalName: "dragRequested" }
    Component { id: fanComponent; Stacks.Fan {} }
    Component {
        id: smallDesktop
        Item {
            width: 400; height: 240
            property alias stacks: localStacks
            property alias folder: localFolder
            Item { id: localFolder; property var model: null }
            Stacks.Desktop { id: localStacks; view: localFolder }
        }
    }

    Item {
        id: folder
        anchors.fill: parent
        readonly property QtObject model: QtObject {
            id: files
            property int size: 19
            property int runRow: -1
            property int selected: -1
            property int menuRow: -1
            signal rowsInserted()
            signal rowsRemoved()
            signal rowsMoved()
            signal layoutChanged()
            signal modelReset()
            signal dataChanged(var top, var bottom, var roles)
            function index(row, col) { return row }
            function rowCount() { return size }
            function data(row, role) {
                const name = "Screenshot_" + (100 + row) + ".txt"
                if (role === Qt.DisplayRole) return name
                if (role === Qt.UserRole+6) return Qt.url("desktop:/" + name)
                if (role === Qt.UserRole+3) return false
                return "text-x-generic"
            }
            function run(row) { runRow = row }
            function clearSelection() { selected = -1 }
            function setSelected(row) { selected = row }
            function openContextMenu(target, modifiers) { menuRow = selected }
        }
    }
    Stacks.Desktop { id: stacks; view: folder }
    TestCase {
        name: "StackFan"
        when: windowShown
        function entries(n) {
            return Array.from({length: n}, (_, i) => ({
                name: "Item " + i, path: Qt.url("file:///tmp/item-" + i), icon: "text-x-generic"
            }))
        }
        function test_capacity() {
            const fan = createTemporaryObject(fanComponent, scene,
                {width: 140, desktop: true, down: true, availableHeight: 280, rows: entries(13)})
            compare(fan.pageSize, 3)
            fan.turn(fan.lastPage)
            compare(fan.count, 1)
            const pager = fan.children.find(c => c instanceof Rectangle)
            verify(pager.visible && pager.x >= 0 && pager.x + pager.width <= fan.width)
            fan.move(1)
            compare(fan.first + fan.current, 12)
            fan.move(1)
            compare(fan.first + fan.current, 0)
            fan.move(-1)
            compare(fan.first + fan.current, 12)
            const narrow = createTemporaryObject(fanComponent, scene, {width: 270, rows: entries(9)})
            narrow.reveal()
            const rows = narrow.children.filter(c => c instanceof Stacks.FanRow)
            compare(rows.length, 9)
            tryVerify(() => rows.every(row => row.opacity === 1))
            for (let row of rows) verify(row.x + row.width <= narrow.width)
        }
        function test_crowded_desktop() {
            const desk = createTemporaryObject(smallDesktop, scene)
            wait(1)
            desk.stacks.groups = ["Images", "Documents", "PDFs", "Folders", "Archives", "Audio"]
                .map(title => ({title, entries: [scene.sample]}))
            // Leave the native view available if stacks would make files unreachable.
            verify(desk.folder.visible)
            desk.width = 700
            tryCompare(desk.folder, "visible", false)
            desk.width = 400
            tryCompare(desk.folder, "visible", true)
        }
        function test_custom_categories() {
            const groups = Files.extensions('{"xlsx":"Sheets","ods":"Sheets"}')
            compare(Files.category("Budget.Q4.XLSX", false, groups), "Sheets")
            compare(Files.category("Budget.ods", true, groups), "Folders")
            compare(Files.category("Readme.pdf", false, groups), "PDFs")
            compare(Files.category("Budget.xlsx", false, Files.extensions("bad")), "Documents")
            tryCompare(stacks, "ready", true)
            const paths = stacks.groups[0].entries.map(e => e.path.toString()).sort()
            stacks.stackGroups = '{"txt":"Field notes"}'
            tryVerify(() => stacks.groups[0]?.title === "Field notes")
            compare(stacks.groups[0].entries.map(e => e.path.toString()).sort(), paths)
            stacks.toggle("Field notes")
            stacks.stackGroups = ""
            tryVerify(() => stacks.groups[0]?.title === "Screenshots")
            compare(stacks.expanded, "")
            compare(stacks.groups[0].entries.map(e => e.path.toString()).sort(), paths)
        }
        function test_download_preview() {
            const fan = createTemporaryObject(fanComponent, scene, {rows: entries(3)})
            const previews = [], opened = []
            fan.previewRequested.connect(path => previews.push(path))
            fan.chosen.connect(entry => opened.push(entry.name))
            fan.reveal()
            keyClick(Qt.Key_Space)
            keyClick(Qt.Key_Up)
            keyClick(Qt.Key_Space)
            compare(previews, ["file:///tmp/item-0"])
            compare(opened, [])
            sampleRow.forceActiveFocus()
            fan.rows = entries(3).reverse()
            fan.reveal(previews[0])
            verify(fan.activeFocus)
            compare(fan.current, 2)
            keyClick(Qt.Key_Return)
            compare(opened, ["Item 0"])
            fan.rows = [{name: "Downloads", openFolder: true, path: Qt.url("file:///tmp")}]
            fan.reveal(previews[0])
            compare(fan.current, -1)
            keyClick(Qt.Key_Enter)
            keyClick(Qt.Key_Up)
            keyClick(Qt.Key_Space)
            compare(previews.length, 1)
            compare(opened.length, 1)
            keyClick(Qt.Key_Enter)
            compare(opened[1], "Downloads")
        }
        function test_keyboard_refresh() {
            const fan = createTemporaryObject(fanComponent, scene, {desktop: true, rows: entries(10)})
            const chosen = []
            fan.chosen.connect(entry => chosen.push(entry.name))
            fan.move(1)
            fan.rows = entries(10)
            fan.choose()
            compare(chosen, ["Item 0"])
            // A new download or a re-sort must not silently retarget Enter.
            fan.rows = entries(10).reverse()
            fan.choose()
            compare(chosen, ["Item 0"])
        }
        function test_click_and_drag() {
            mousePress(sampleRow,245,33)
            mouseMove(sampleRow,247,33)
            mouseRelease(sampleRow,247,33)
            compare(clicks.count,1)
            compare(drags.count,0)
            for (const desktop of [false,true]) {
                sampleRow.desktop = desktop
                for (const x of [140,245]) {
                    mousePress(sampleRow,x,33)
                    mouseMove(sampleRow,x-40,33)
                    mouseMove(sampleRow,x-45,33)
                    mouseRelease(sampleRow,x-45,33)
                }
            }
            compare(drags.count,4)
            compare(drags.signalArguments[0][0].toString(),scene.sample.path.toString())
            compare(clicks.count,1)
        }
        function test_payload() {
            const path = Files.localUrl(Qt.url("desktop:/A%20%231%20%252F%3F%20☃.txt"),Qt.url("file:///tmp/My%20Desktop/"))
            const data = Files.dragData(path)
            compare(data["text/plain"],"/tmp/My Desktop/A #1 %2F? ☃.txt")
            compare(data["text/uri-list"].length,1)
            compare(data["text/uri-list"][0].toString(),path.toString())
            const other = Qt.url("file:///mnt/data/something")
            compare(Files.localUrl(other,Qt.url("file:///tmp")),other)
            compare(Files.dragData(other)["text/plain"],"/mnt/data/something")
        }
        function test_press_refresh() {
            const before = drags.count
            for (const same of [true, false]) {
                mousePress(sampleRow, 245, 33)
                sampleRow.entry = same ? Object.assign({}, scene.sample) : entries(1)[0]
                mouseMove(sampleRow, 200, 33)
                mouseRelease(sampleRow, 200, 33)
                sampleRow.entry = scene.sample
                compare(drags.count, before + 1)
            }
        }
        function test_stack() {
            tryCompare(stacks,"ready",true)
            compare(folder.visible,false)
            const overlay = scene.children.find(c => c.children.some(i => i instanceof Stacks.Fan))
            const fan = overlay.children.find(c => c instanceof Stacks.Fan)
            mouseClick(scene,790,60)
            tryCompare(stacks,"expanded","Screenshots")
            verify(fan.paged && fan.down)
            verify(fan.height <= fan.availableHeight)
            verify(fan.rows[0].name === "Screenshot_118.txt")
            wait(450)
            mouseClick(fan,fan.width-30,44,Qt.RightButton)
            compare(files.menuRow,18)
            compare(files.runRow,-1)
            keyClick(Qt.Key_PageDown)
            compare(fan.page,1)
            keyClick(Qt.Key_Down)
            const row = 18 - fan.first
            keyClick(Qt.Key_Return)
            compare(files.runRow,row)
            compare(stacks.expanded,"")
            mouseClick(scene,790,60)
            compare(fan.page,0)
            keyClick(Qt.Key_Up)
            compare(fan.current,fan.count-1)
            keyClick(Qt.Key_Escape)
            compare(stacks.expanded,"")
            mouseClick(scene,790,60)
            mouseClick(scene,10,10)
            compare(stacks.expanded,"")
            stacks.toggle("Screenshots")
            fan.turn(1)
            files.size = 1
            files.modelReset()
            tryCompare(fan,"count",1)
            compare(fan.page,0)
            files.size = 0
            files.modelReset()
            tryCompare(folder,"visible",true)
            compare(stacks.expanded,"")
        }
    }
}
