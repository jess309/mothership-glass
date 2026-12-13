#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail
out="$(realpath -m "${1:?supply an output file}")"
cd "$(dirname "$0")"
tmp="$(mktemp -d)"
trap 'rm -rf -- "$tmp"' EXIT

includes=(-I/usr/include/kwin -I/usr/include/KF6)
for module in KConfig KConfigCore KConfigGui KCoreAddons KWindowSystem; do
    includes+=("-I/usr/include/KF6/$module")
done
qt=(Qt6Quick Qt6Qml Qt6Core Qt6Gui Qt6DBus)
/usr/lib/qt6/moc "${includes[@]}" $(pkg-config --cflags "${qt[@]}") bridge.cpp -o "$tmp/bridge.moc"
g++ -std=c++23 -Wall -Wextra ${CPPFLAGS:-} ${CXXFLAGS:--O2} -fvisibility=hidden \
    -fPIC -shared -Wl,-z,now,-z,relro,-z,defs "${includes[@]}" -I"$tmp" bridge.cpp \
    -o "$out" ${LDFLAGS:-} -lkwin $(pkg-config --cflags --libs "${qt[@]}")
