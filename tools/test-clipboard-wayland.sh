#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
testroot="$(mktemp -d)"
# A helper may still flush its cache after the test bus closes. Keep a
# persistent cleanup error visible, and never retry the actual tests here.
cleanup() {
    for delay in 0.1 0.25 0.5; do
        if rm -rf -- "$testroot" 2>/dev/null; then return 0; fi
        sleep "$delay"
    done
    rm -rf -- "$testroot"
}
trap cleanup EXIT
mkdir -m700 "$testroot/runtime" "$testroot/config" "$testroot/data" "$testroot/cache"
export XDG_RUNTIME_DIR="$testroot/runtime"
export XDG_CONFIG_HOME="$testroot/config"
export XDG_DATA_HOME="$testroot/data"
export XDG_CACHE_HOME="$testroot/cache"
export LIBGL_ALWAYS_SOFTWARE=1
unset WAYLAND_DISPLAY DISPLAY DBUS_SESSION_BUS_ADDRESS
dbus-run-session -- bash -euc '
kwin_wayland --virtual --socket mothership-clipboard-test >"$XDG_RUNTIME_DIR/compositor.log" 2>&1 &
compositor=$!
# Wait for KWin to release its runtime directory before the outer cleanup.
stop_compositor() {
    kill "$compositor" 2>/dev/null || true
    wait "$compositor" 2>/dev/null || true
}
trap stop_compositor EXIT
export WAYLAND_DISPLAY=mothership-clipboard-test
for attempt in {1..100}; do
    test ! -S "$XDG_RUNTIME_DIR/$WAYLAND_DISPLAY" || break
    sleep 0.1
done
test -S "$XDG_RUNTIME_DIR/$WAYLAND_DISPLAY" || { tail -n 30 "$XDG_RUNTIME_DIR/compositor.log"; exit 1; }
python -B tests/wayland_clipboard_smoke.py
dbus-run-session -- python -B tests/session_signal_smoke.py
'
