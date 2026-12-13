// SPDX-License-Identifier: GPL-3.0-only
// Add only the missing edges on the primary screen, never replace an existing panel.
(function () {
    const existing = panels().filter(p => p.screen === 0);
    const created = [];
    function create(edge, height, widgets) {
        if (existing.some(p => p.location === edge)) {
            print("Kept the existing " + edge + " panel. ");
            return;
        }
        const p = new Panel();
        created.push(p);
        p.screen = 0;
        p.location = edge;
        p.height = height;
        p.alignment = "center";
        p.opacity = "translucent";
        p.floating = edge === "bottom";
        p.lengthMode = p.floating ? "fit" : "fill";
        p.hiding = p.floating ? "dodgewindows" : "none";
        widgets.forEach(id => {
            const item = p.addWidget(id);
            if (!item || item.type !== id) throw new Error("Missing widget " + id);
            if (id === "org.kde.plasma.kickoff") {
                item.currentConfigGroup = ["General"];
                item.writeConfig("icon", "mothership-menu-symbolic");
                item.reloadConfig();
            } else if (id === "org.kde.plasma.icontasks") {
                item.currentConfigGroup = ["General"];
                item.writeConfig("showToolTips", false);
                item.reloadConfig();
            } else if (id === "org.kde.plasma.panelspacer") {
                item.currentConfigGroup = ["General"];
                item.writeConfig("expanding", true);
                item.reloadConfig();
            } else if (id === "org.kde.plasma.digitalclock") {
                item.currentConfigGroup = ["Appearance"];
                item.writeConfig("showDate", true);
                item.writeConfig("dateDisplayFormat", 1);
                item.writeConfig("dateFormat", "custom");
                item.writeConfig("customDateFormat", "ddd MMM d");
                item.reloadConfig();
            }
        });
        print("Added a " + edge + " panel. ");
    }
    try {
        create("top", 32, ["org.kde.plasma.kickoff", "org.kde.plasma.appmenu",
            "org.kde.plasma.panelspacer", "org.kde.plasma.digitalclock",
            // Control Center uses Plasma's tray host for live icons and menus.
            "org.kde.plasma.panelspacer", "org.kde.plasma.systemtray",
            "local.mothership.controlcenter", "local.mothership.clearbar"]);
        create("bottom", 66, ["org.kde.plasma.icontasks", "org.kde.plasma.kickerdash"]);
    } catch (e) {
        for (const panel of created) panel.remove();
        throw e;
    }
})();
