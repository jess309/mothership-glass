// SPDX-License-Identifier: GPL-3.0-only
// Explicit setup only. Runtime gestures never create, remove or reorder widgets.
(function (enable) {
    const bridge = "local.mothership.notificationgesture";
    const all = panels();
    const matches = (panel, plugin) => panel.widgets().filter(w => w.type === plugin);
    const installed = all.reduce((found,p) => found.concat(matches(p,bridge)), []);
    if (installed.length > 1) throw new Error("More than one Mothership Notification Gesture widget.");
    if (!enable) {
        if (installed.length) installed[0].remove();
        print("disabled");
        return;
    }
    const trays = all.filter(p => p.location === "top" && matches(p, "org.kde.plasma.systemtray").length === 1);
    const preferred = trays.filter(p => matches(p, "local.mothership.controlcenter").length === 1);
    const bar = preferred.length === 1 ? preferred[0] : trays.length === 1 ? trays[0] : null;
    if (!bar) throw new Error("Choose one top panel with a Plasma system tray.");
    if (installed.length && !matches(bar, bridge).length) throw new Error("The gesture widget is on a different panel.");
    const widget = installed[0] || bar.addWidget(bridge);
    if (!widget || widget.type !== bridge) throw new Error("Install Mothership Notification Gesture first.");
    if (!widget.globalShortcut) widget.globalShortcut = "";
    print(String(widget.id));
})(__ENABLE__);
