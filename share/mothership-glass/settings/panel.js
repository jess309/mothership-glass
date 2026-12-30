// SPDX-License-Identifier: GPL-3.0-only
// The only substitution is a validated JSON object. Never interpolate command text.
(function (request) {
    const all = panels();
    const widgets = (p, type) => p.widgets().filter(w => w.type === type);
    const one = a => a.length === 1 ? a[0] : null;
    const cc = "local.mothership.controlcenter";
    const clock = "org.kde.plasma.digitalclock";
    const bars = all.filter(p => p.location === "top");
    const top = one(bars.filter(p => widgets(p, cc).length)) || one(bars);
    const bottoms = all.filter(p => p.location === "bottom" && (!top || p.screen === top.screen));
    const dock = one(bottoms.filter(p => widgets(p,"org.kde.plasma.icontasks").length)) || one(bottoms);
    const reflection = "local.mothership.shelf";
    const mirrors = dock ? widgets(dock, reflection) : [];
    const canMirror = dock && widgets(dock,"org.kde.plasma.icontasks").length === 1 && mirrors.length <= 1;
    const center = top && one(widgets(top, cc));
    const time = top && one(widgets(top, clock));
    const tasks = dock && one(widgets(dock, "org.kde.plasma.icontasks"));
    const screen = dock || top;
    const folder = one(desktops().filter(d => (!screen || d.screen === screen.screen) &&
                                          d.type === "org.kde.plasma.folder"));
    const state = {targets: [top?.id || 0, dock?.id || 0, time?.id || 0, center?.id || 0, tasks?.id || 0, folder?.id || 0],
                   mirror: canMirror ? mirrors.length === 1 : null,
                   clearBar: !!top && !!widgets(top,"local.mothership.clearbar").length,
                   hasTray: !!top && !!widgets(top,"org.kde.plasma.systemtray").length,
                   version: center?.version || "", values: {}};
    if (request.targets && JSON.stringify(request.targets) !== JSON.stringify(state.targets)) {
        print(JSON.stringify({error:"Panel layout changed. Reload settings before applying."}));
        return;
    }
    const edits = request.edits || {};
    if ("dockMirror" in edits && edits.dockMirror !== state.mirror) {
        if (!canMirror) {
            print(JSON.stringify({error:"The dock changed. Reload settings first."}));
            return;
        }
        if (edits.dockMirror) {
            const helper = dock.addWidget(reflection);
            if (!helper || helper.type !== reflection) {
                print(JSON.stringify({error:"Could not load Mothership Dock Reflections."}));
                return;
            }
        } else {
            mirrors[0].remove();
        }
        state.mirror = widgets(dock, reflection).length === 1;
    }
    function panel(p, prefix, keys) {
        if (!p) return;
        for (const prop of keys) {
            const key = prefix + prop;
            if (key in edits) p[prop] = edits[key];
            state.values[key] = p[prop];
        }
    }
    function widget(a, group, defaults) {
        if (!a) return;
        a.currentConfigGroup = [group];
        let changed = false;
        for (const k of Object.keys(defaults)) {
            if (k in edits) {
                a.writeConfig(k, edits[k]);
                changed = true;
            }
            const v = a.readConfig(k, defaults[k]);
            state.values[k] = typeof defaults[k] === "boolean" ? String(v) === "true"
                : typeof defaults[k] === "string" ? String(v) : Number(v);
        }
        if (changed) a.reloadConfig();
    }
    // Contain changes to the dock and its matching Folder View. Neither surface
    // is created here. Hidden helpers retain their configuration for Undo.
    const plugin = "local.mothership.stacks";
    const waste = "org.kde.plasma.trash";
    function helper(surface, defaults) {
        if (!surface) return null;
        const matches = widgets(surface, plugin);
        if (matches.length > 1) return null;
        let a = one(matches);
        if (!a && Object.keys(defaults).some(k => edits[k])) {
            a = surface.addWidget(plugin);
            if (!a || a.type !== plugin) throw Error("Install the Mothership Stacks widget first.");
            a.currentConfigGroup = ["General"];
            // The standalone widget defaults to showing a fan. Quiet hover
            // alone must never turn the fan on.
            for (const k of Object.keys(defaults)) a.writeConfig(k, edits[k] ?? (typeof defaults[k] === "string" ? "" : false));
            a.reloadConfig();
        }
        if (a) widget(a, "General", defaults);
        else for (const k of Object.keys(defaults)) state.values[k] = typeof defaults[k] === "string" ? "" : false;
        return a;
    }
    if (canMirror) widget(one(widgets(dock, reflection)), "General", {dockWave:false});
    helper(folder, {desktopStacks:true, stackGroups:""});
    if (tasks) {
        widget(tasks, "General", {groupingStrategy:1, onlyGroupWhenFull:false, iconSpacing:1,
               showToolTips:true, unhideOnAttention:true, fill:false,
               showOnlyCurrentDesktop:false, showOnlyCurrentScreen:false});
        // Add only ordinary application IDs. Never reserialize URLs, activity
        // filters or other custom launcher entries whose escaping may differ.
        if (request.pin && /^[a-zA-Z0-9._+-]+\.desktop$/.test(request.pin)) {
            const read = () => String(tasks.readConfig("launchers", "")).split(",").filter(Boolean);
            const pins = read();
            const value = "applications:" + request.pin;
            if (pins.length && pins.every(id => /^preferred:\/\/[a-zA-Z0-9._+-]+$/.test(id) || /^applications:[a-zA-Z0-9._+-]+\.desktop$/.test(id))) {
                if (!pins.includes(value)) {
                    tasks.writeConfig("launchers", pins.concat(value));
                    tasks.reloadConfig();
                }
                state.pinned = JSON.stringify(read()) === JSON.stringify(pins.includes(value) ? pins : pins.concat(value));
            }
        }
        const stack = helper(dock, {downloadsFan:true, quietHover:false});
        const bins = widgets(dock, waste);
        if (bins.length <= 1) {
            let trash = one(bins);
            if (edits.trash === true && !trash) {
                trash = dock.addWidget(waste);
                if (!trash || trash.type !== waste) throw Error("Install the Plasma Trash widget first.");
            } else if (edits.trash === false && trash) {
                trash.remove();
            }
            state.values.trash = !!widgets(dock, waste).length;
            if (request.placeFan && stack && trash && state.values.downloadsFan) {
                state.placed = stack.index >= 0 && trash.index >= 0;
                if (state.placed && stack.index !== trash.index - 1)
                    stack.index = trash.index - (stack.index < trash.index ? 1 : 0);
            }
        }
    }
    panel(top,"top",["height","floating"]);
    panel(dock,"dock",["height","floating","hiding"]);
    widget(time,"Appearance",{showDate:true,showSeconds:1,dateDisplayFormat:0});
    widget(center,"General",{integrateTray:true,showMedia:true,showLabels:true,showTools:true,trayColumns:6});
    print(JSON.stringify(state));
})(__REQUEST__);
