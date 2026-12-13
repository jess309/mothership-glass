#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-only
set -eu
cd "$(dirname "$0")/.."
temp="$(mktemp -d)"
trap 'rm -rf -- "$temp"' EXIT
g++ -std=c++20 -fPIC tools/preview.cpp -I/usr/include/KF6/KSvg -lKF6Svg \
    $(pkg-config --cflags --libs Qt6Gui Qt6Svg) -o "$temp/preview"
QT_QPA_PLATFORM=offscreen "$temp/preview"
