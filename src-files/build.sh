#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-only
set -euo pipefail
cd "$(dirname "$0")"
includes=()
for module in KIO KIOCore KIOGui KIOWidgets KIOFileWidgets CoreAddons KCoreAddons KJobWidgets KWidgetsAddons KWindowSystem KConfigCore KConfig KService KCompletion KXmlGui KIconThemes KBookmarks KBookmarksWidgets KGuiAddons KNotifications KItemModels KItemViews KSolid Solid KFileMetaData KColorScheme; do
    [[ ! -d /usr/include/KF6/$module ]] || includes+=("-I/usr/include/KF6/$module")
done
g++ -std=c++20 -fPIC -Wall -Wextra ${CPPFLAGS:-} ${CXXFLAGS:--O2} "${includes[@]}" \
   "${SOURCE:-main.cpp}" -o "${1:?supply output file}" ${LDFLAGS:-} \
   -lKF6KIOFileWidgets -lKF6KIOWidgets -lKF6KIOGui -lKF6KIOCore -lKF6CoreAddons \
   -lKF6JobWidgets -lKF6ItemViews -lKF6WidgetsAddons -lKF6WindowSystem \
   $(pkg-config --cflags --libs Qt6Widgets Qt6Network Qt6DBus Qt6Svg Qt6Concurrent Qt6Pdf ${TEST_MODULE:-})
