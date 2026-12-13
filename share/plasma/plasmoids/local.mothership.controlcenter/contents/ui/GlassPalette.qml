// SPDX-License-Identifier: GPL-3.0-only
import QtQuick
import org.kde.ksvg as KSvg

QtObject {
    readonly property bool light: KSvg.ImageSet.imageSetName.startsWith("MothershipGlassDay")
    readonly property color primary: light ? "#14243b" : "#f9fbff"
    readonly property color secondary: light ? "#384f68" : "#c4d3e9"
    readonly property color hover: light ? "#17253c57" : "#22ffffff"
}
