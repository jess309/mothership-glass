#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-only
# Exercise native apps without connecting to a desktop or starting a browser.
set -euo pipefail
cd "$(dirname "$0")/.."
root="$(mktemp -d)"
trap 'rm -rf -- "$root"' EXIT
export HOME="$root/home" XDG_RUNTIME_DIR="$root/runtime"
export XDG_CONFIG_HOME="$root/config" XDG_DATA_HOME="$root/data"
export XDG_CACHE_HOME="$root/cache" XDG_STATE_HOME="$root/state"
export QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software QT_FORCE_STDERR_LOGGING=1
unset DBUS_SESSION_BUS_ADDRESS WAYLAND_DISPLAY DISPLAY TEST_LIGHT
mkdir -m700 "$HOME" "$XDG_RUNTIME_DIR"

g++ -std=c++20 -fPIC -Wall -Wextra src-webapps/tests.cpp -o "$root/profiles" $(pkg-config --cflags --libs Qt6Core)
"$root/profiles"
SOURCE=tests.cpp TEST_MODULE=Qt6Test src-files/build.sh "$root/files"
dbus-run-session -- "$root/files"
TEST_LIGHT=1 dbus-run-session -- "$root/files"
