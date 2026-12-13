#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-only
set -euo pipefail
cd "$(dirname "$0")"
g++ -std=c++20 -fPIC -Wall -Wextra ${CPPFLAGS:-} ${CXXFLAGS:--O2} \
    -I/usr/include/KF6/KWindowSystem main.cpp -o "${1:?supply output file}" ${LDFLAGS:-} \
    -lKF6WindowSystem $(pkg-config --cflags --libs Qt6Widgets)
