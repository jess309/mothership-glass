#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-only
set -eu
cd "$(dirname "$0")"
out="${1:?supply an absolute plugin output file}"
tmp="$(mktemp -d)"
trap 'rm -rf -- "$tmp"' EXIT
/usr/lib/qt6/moc $(pkg-config --cflags Qt6Widgets) portal.cpp -o "$tmp/portal.moc"
SOURCE="$PWD/portal.cpp" CXXFLAGS="${CXXFLAGS:--O2} -shared -I$tmp" ../src-files/build.sh "$out"
