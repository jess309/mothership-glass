#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-only
set -euo pipefail
cd "$(dirname "$0")"
g++ -std=c++20 -fPIC -Wall -Wextra ${CPPFLAGS:-} ${CXXFLAGS:--O2} \
    voice.cpp -o "${1:?supply output file}" ${LDFLAGS:-} \
    $(pkg-config --cflags --libs Qt6WebEngineWidgets)
g++ -std=c++20 -fPIC -Wall -Wextra ${CPPFLAGS:-} ${CXXFLAGS:--O2} \
    browser.cpp -o "$(dirname "$1")/mothership-browser" ${LDFLAGS:-} \
    $(pkg-config --cflags --libs Qt6WebEngineWidgets)
