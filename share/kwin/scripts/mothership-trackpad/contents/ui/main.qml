// SPDX-License-Identifier: GPL-3.0-only
import QtQuick
import org.kde.kwin

Item {
    property bool confirmed: false
    Component.onCompleted: console.log("Mothership swipe ready: three fingers up -> Overview (v1.2)")
    DBusCall {
        id: overview
        service: "org.kde.kglobalaccel"
        path: "/component/kwin"
        method: "invokeShortcut"
        arguments: ["Overview"]
        onFinished: {
            if (!confirmed) {
                console.log("Mothership swipe: first three-finger Overview action accepted")
                confirmed = true
            }
        }
        onFailed: console.warn("Mothership swipe: Overview action failed")
    }
    SwipeGestureHandler {
        deviceType: SwipeGestureHandler.Touchpad
        direction: SwipeGestureHandler.Direction.Up
        fingerCount: 3
        onActivated: Qt.callLater(function() { overview.call() })
    }
}
