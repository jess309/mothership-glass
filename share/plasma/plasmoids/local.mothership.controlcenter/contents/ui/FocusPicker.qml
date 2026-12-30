// SPDX-License-Identifier: GPL-3.0-only
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic as QQC

Surface {
    id: picker
    required property FocusController controller
    signal settings()
    property int editing: -2
    property var selectedApps: []
    property int days: 127
    property var triggers: []
    function deadline() {
        const end = new Date()
        if (duration.currentIndex === 1) return end.getTime() + 3600000
        if (duration.currentIndex === 2) {
            if (end.getHours() >= 18) end.setDate(end.getDate() + 1)
            end.setHours(duration.evening ? 7 : 18, 0, 0, 0)
            return end.getTime()
        }
        return undefined
    }
    property bool confirming: false
    GlassPalette { id: glass }
    implicitHeight: form.implicitHeight + 16
    onVisibleChanged: if (!visible) {
        editing = -2
        duration.currentIndex = 0
    }

    function edit(index) {
        const mode = controller.modes[index]
        nameField.text = mode?.name ?? ""
        selectedApps = mode?.apps.slice() ?? []
        rule.currentIndex = mode?.silence ? 1 : 0
        daily.checked = !!mode?.scheduled
        days = mode?.days ?? 127
        controller.scanWindows()
        triggers = ["No app trigger"].concat(Array.from(new Set(controller.runningApps.concat(
            controller.applications, mode?.trigger ? [mode.trigger] : []))))
        trigger.currentIndex = Math.max(0, triggers.indexOf(mode?.trigger))
        startTime.text = mode?.start || "09:00"
        endTime.text = mode?.end || "17:00"
        error.text = ""
        confirming = false
        editing = index
        nameField.forceActiveFocus()
    }

    component Field: QQC.TextField {
        color: glass.primary
        placeholderTextColor: glass.secondary
        leftPadding: 10
        implicitHeight: 32
        background: Rectangle {
            radius: 8
            color: glass.hover
            border.color: parent.activeFocus ? "#7abcd9ff" : "#35bbc8db"
        }
    }
    component Button: QQC.Button {
        implicitHeight: 32
        palette.buttonText: glass.primary
        palette.highlightedText: "#ffffff"
        background: Rectangle {
            radius: 8
            color: parent.highlighted ? "#316ed4" : glass.hover
            border.color: parent.visualFocus || parent.hovered ? glass.primary : "transparent"
        }
    }
    component Options: QQC.ComboBox {
        implicitHeight: 34
        palette.buttonText: glass.primary
        palette.text: glass.primary
        palette.window: glass.light ? "#f2f6fc" : "#24344a"
        palette.windowText: glass.primary
        background: Rectangle {
            radius: 8
            color: glass.hover
            border.color: parent.visualFocus ? glass.primary : "#35bbc8db"
        }
    }
    component Label: Text {
        width: parent.width
        color: glass.secondary
        font.pixelSize: 13
        textFormat: Text.PlainText
        wrapMode: Text.WordWrap
    }
    component Action: MenuChoice {
        Accessible.role: Accessible.Button
    }
    Column {
        id: form
        x: 10; y: 8
        spacing: 4
        width: parent.width - 20
        Label {
            text: picker.editing === -2 ? "Focus" : picker.editing < 0 ? "New Focus" : "Edit Focus"
            font.weight: Font.DemiBold
            color: glass.primary
        }
        Label {
            visible: picker.controller.inhibited
            text: "Another app is also silencing notifications."
        }
        Column {
            visible: picker.editing === -2
            width: parent.width
            MenuChoice {
                text: "Off"
                selected: !picker.controller.quiet
                onClicked: picker.controller.choose(null)
            }
            MenuChoice {
                text: "Do Not Disturb · 1 hour"
                selected: picker.controller.quiet && !picker.controller.active
                onClicked: picker.controller.oneHour()
            }
            Options {
                id: duration
                width: parent.width
                readonly property bool evening: new Date(picker.controller.now).getHours() >= 18
                model: ["Until turned off", "For one hour", evening
                        ? "Until tomorrow morning (07:00)" : "Until this evening (18:00)"]
                Accessible.name: "Duration for the next Focus"
            }
            Repeater {
                model: picker.controller.modes
                delegate: Row {
                    id: modeRow
                    required property int index
                    required property var modelData
                    width: parent.width
                    MenuChoice {
                        width: parent.width - editButton.width
                        text: modeRow.modelData.name + (modeRow.modelData.scheduled
                                ? "  ·  " + modeRow.modelData.start + "–" + modeRow.modelData.end : "")
                        selected: picker.controller.active?.name === modeRow.modelData.name
                        onClicked: picker.controller.choose(modeRow.modelData, picker.deadline())
                    }
                    Action {
                        id: editButton
                        width: 70
                        text: "Edit"
                        Accessible.name: "Edit " + modeRow.modelData.name
                        onClicked: picker.edit(modeRow.index)
                    }
                }
            }
            Action { text: "+ New Focus…"; onClicked: picker.edit(-1) }
            Action { text: "Notification Settings…"; onClicked: picker.settings() }
        }
        Column {
            width: parent.width
            visible: picker.editing !== -2
            spacing: 6
            Field {
                id: nameField
                objectName: "modeName"
                width: parent.width
                maximumLength: 40
                placeholderText: "Name, e.g. Work"
                Accessible.name: "Focus name"
            }
            Row {
                spacing: 6
                QQC.CheckBox {
                    id: daily
                    objectName: "schedule"
                    indicator: Rectangle {
                        width: 18; height: 18; radius: 5
                        x: daily.leftPadding; anchors.verticalCenter: parent.verticalCenter
                        color: daily.checked ? "#316ed4" : glass.hover
                        border.color: daily.visualFocus ? glass.primary : "#70889cb3"
                        Mark { visible: daily.checked; anchors.centerIn: parent; width: 14; height: 14; glyph: "check" }
                    }
                    text: "Schedule"
                    palette.windowText: glass.primary
                }
                Field {
                    id: startTime
                    visible: daily.checked
                    width: 76
                    maximumLength: 5
                    Accessible.name: "Start time, HH:mm"
                }
                Label { visible: daily.checked; width: implicitWidth; text: "to"; anchors.verticalCenter: parent.verticalCenter }
                Field {
                    id: endTime
                    visible: daily.checked
                    width: 76
                    maximumLength: 5
                    Accessible.name: "End time, HH:mm"
                }
            }
            Row {
                visible: daily.checked
                width: parent.width
                spacing: 3
                Repeater {
                    model: [1, 2, 3, 4, 5, 6, 0]
                    delegate: Button {
                        required property int modelData
                        text: ["Su", "Mo", "Tu", "We", "Th", "Fr", "Sa"][modelData]
                        width: Math.floor((parent.width - 18) / 7)
                        highlighted: !!(picker.days & (1 << modelData))
                        Accessible.checked: highlighted
                        onClicked: picker.days ^= 1 << modelData
                    }
                }
            }
            Label { text: "Also turn on while this app has a window open" }
            Options {
                id: trigger
                width: parent.width
                model: picker.triggers
                Accessible.name: "App trigger"
            }
            Options {
                id: rule
                width: parent.width
                model: ["Allow only selected apps", "Silence selected apps"]
                Accessible.name: "Notification rule"
            }
            Label { id: error; visible: !!text; color: glass.primary }
            Row {
                width: parent.width
                spacing: 6
                Button {
                    objectName: "saveMode"
                    text: "Save"
                    highlighted: true
                    onClicked: {
                        error.text = picker.controller.saveMode(picker.editing, {
                            name: nameField.text, apps: picker.selectedApps, silence: rule.currentIndex === 1,
                            trigger: trigger.currentIndex > 0 ? trigger.currentText : "",
                            scheduled: daily.checked, days: picker.days, start: startTime.text, end: endTime.text
                        })
                        if (!error.text) picker.editing = -2
                    }
                }
                Button { text: "Cancel"; onClicked: picker.editing = -2 }
                Button {
                    visible: picker.editing >= 0
                    text: picker.confirming ? "Confirm removal" : "Remove"
                    onClicked: {
                        if (!picker.confirming) { picker.confirming = true; return }
                        picker.controller.removeMode(picker.editing)
                        picker.editing = -2
                    }
                }
            }
            Label { text: "Apps appear here after sending a notification. Critical alerts follow Plasma settings." }
            Repeater {
                model: picker.editing === -2 ? [] : Array.from(new Set(picker.controller.applications.concat(picker.selectedApps)))
                delegate: MenuChoice {
                    required property string modelData
                    text: modelData.replace(/^org\.kde\./, "").replace(/^./, s => s.toUpperCase())
                    QQC.ToolTip.visible: hovered
                    QQC.ToolTip.text: modelData
                    Accessible.role: Accessible.CheckBox
                    selected: picker.selectedApps.includes(modelData)
                    onClicked: picker.selectedApps = selected ? picker.selectedApps.filter(id => id !== modelData)
                                                         : picker.selectedApps.concat([modelData])
                }
            }
        }
    }
}
