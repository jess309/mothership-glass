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
    const state = {targets: [top?.id || 0, dock?.id || 0, time?.id || 0, center?.id || 0],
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
            state.values[k] = a.readConfig(k, defaults[k]);
        }
        if (changed) a.reloadConfig();
    }
    panel(top,"top",["height","floating"]);
    panel(dock,"dock",["height","floating","hiding"]);
    widget(time,"Appearance",{showDate:true,showSeconds:1,dateDisplayFormat:0});
    widget(center,"General",{integrateTray:true,showMedia:true,showLabels:true,showTools:true,trayColumns:6});
    print(JSON.stringify(state));
})(__REQUEST__);
