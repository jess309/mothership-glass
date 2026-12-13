// SPDX-License-Identifier: GPL-3.0-only
// Mothership Window Height. Run only when an ordinary app window appears.
"use strict";
const fraction = 0.80;
const vertical = 1; // KWin::MaximizeVertical flag, also set in MaximizeFull.
const pending = new Map();

function eligible(w) {
    return w && !w.deleted && w.normalWindow && w.managed &&
        !w.specialWindow && !w.transient && !w.dialog && !w.popupWindow &&
        !w.skipTaskbar && !w.minimized && !w.fullScreen && !w.tile &&
        !w.move && !w.resize && w.resizeable;
}

function centerAndFit(w) {
    if (!w.moveable) return;
    // This returns a detached KWin::RectF for this monitor, excluding panels.
    const dest = workspace.clientArea(KWin.MaximizeArea, w);
    const g = w.frameGeometry;
    if (!(dest.width > 0 && dest.height > 0 && g.height > 0 && g.width > 0)) return;
    const minHeight = w.minSize ? Math.max(0, w.minSize.height) : 0;
    const cap = Math.max(minHeight, Math.floor(dest.height * fraction));
    const height = Math.min(g.height, cap);
    const width = g.width;
    const x = Math.round(dest.x + Math.max(0, (dest.width - width) / 2));
    const y = Math.round(dest.y + Math.max(0, (dest.height - height) / 2));
    if (g.x === x && g.y === y && g.height === height) return;
    // On KWin 6.8, changing x/y also moves the edges. Set dimensions last.
    dest.x = x;
    dest.y = y;
    dest.width = width;
    dest.height = height;
    w.frameGeometry = dest;
}

function onOpen(w) {
    if (!eligible(w) || pending.has(w)) return;
    const timer = new QTimer();
    timer.singleShot = true;
    let restoring = false;
    let attempts = 0;

    function finish() {
        if (!pending.delete(w)) return;
        timer.stop();
        timer.timeout.disconnect(check);
        if (!w.deleted) {
            w.closed.disconnect(finish);
            w.interactiveMoveResizeStarted.disconnect(finish);
            w.fullScreenChanged.disconnect(finish);
            w.tileChanged.disconnect(finish);
        }
    }

    function check() {
        if (!eligible(w)) { finish(); return; }
        // Let Wayland acknowledge the restore before reading the app's width.
        // Never send a second unmaximize request or enforce a permanent limit.
        if ((w.maximizeMode & vertical) !== 0) {
            if (++attempts > 12) { finish(); return; }
            if (!restoring) {
                restoring = true;
                w.setMaximize(false, false);
            }
            if (pending.has(w)) timer.start(40);
            return;
        }
        finish();
        centerAndFit(w);
    }

    pending.set(w, timer);
    w.closed.connect(finish);
    w.interactiveMoveResizeStarted.connect(finish);
    w.fullScreenChanged.connect(finish);
    w.tileChanged.connect(finish);
    timer.timeout.connect(check);
    // Give the application one short interval to supply its saved size.
    timer.start(70);
}

workspace.windowAdded.connect(onOpen);
