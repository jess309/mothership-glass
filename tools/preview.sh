#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-only
# Generate the README from local theme code without any desktop captures.
set -eu
cd "$(dirname "$0")/.."
temp="$(mktemp -d)"
trap 'rm -rf -- "$temp"' EXIT
export XDG_CACHE_HOME="$temp/cache" XDG_CONFIG_HOME="$temp/config"
export QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software QT_SCALE_FACTOR=2
export QT_FORCE_STDERR_LOGGING=1 QT_QUICK_CONTROLS_STYLE=Basic
export DBUS_SESSION_BUS_ADDRESS=unix:path=/dev/null
cp tools/ControlPreview.qml "$temp/"
PYTHONPATH=share/mothership-glass/settings python3 -B - "$temp" <<'PY'
import sys
from pathlib import Path
from shelf import shelf, lights
from themes import frame
out = Path(sys.argv[1])
ui = Path('share/plasma/plasmoids/local.mothership.controlcenter/contents/ui')
(out/'controls').mkdir()
for name in ('GlassPalette', 'Mark', 'IconButton', 'SwitchRow', 'Surface', 'Level'):
    f = ui / (name+'.qml')
    data = f.read_text()
    if name == 'GlassPalette':
        data = data.replace('import org.kde.ksvg as KSvg', '').replace(
            'KSvg.ImageSet.imageSetName.startsWith("MothershipGlassDay")', 'previewDay')
    (out/'controls'/f.name).write_text(data)
root = Path('share/plasma/desktoptheme/MothershipGlass')
for day,variant in [(False,'night'), (True,'day')]:
    panel = frame(root/'widgets/panel-background',.47,day,.35)
    (out/(variant+'-dock.svg')).write_text(panel)
    (out/(variant+'-snow.svg')).write_text(shelf(panel,.35,day))
    (out/(variant+'-popup.svg')).write_text(frame(root/'dialogs/background',.59,day))
(out/'lights.svg').write_text(lights((root/'widgets/tasks.svg').read_text()))
PY
g++ -std=c++20 -O2 -fPIC tools/preview.cpp -I/usr/include/KF6/KSvg -lKF6Svg \
    $(pkg-config --cflags --libs Qt6Quick Qt6Svg libwebpmux libwebp) -o "$temp/preview"
"$temp/preview" "$temp"
