#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-only
# Render the README media from local theme code without any desktop captures.
set -euo pipefail
video=
if [[ $# == 2 && $1 == --video ]]; then
    video="$(realpath -m -- "$2")"
    command -v ffmpeg >/dev/null
    if [[ -e "$video" ]]; then
        echo "Choose a new video path. $video already exists." >&2
        exit 2
    fi
elif (( $# )); then
    echo "Usage: $0 [--video /path/to/preview.mp4]" >&2
    exit 2
fi
cd "$(dirname "$0")/.."
temp="$(mktemp -d)"
trap 'rm -rf -- "$temp"' EXIT
export HOME="$temp/Studio" XDG_STATE_HOME="$temp/state" XDG_DATA_HOME="$temp/data"
mkdir -p "$HOME"
unset WAYLAND_DISPLAY DISPLAY QT_STYLE_OVERRIDE
export XDG_DATA_DIRS=/usr/share XDG_CACHE_HOME="$temp/cache" XDG_CONFIG_HOME="$temp/config"
export QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software QT_SCALE_FACTOR=2
export QT_FORCE_STDERR_LOGGING=1 QT_QUICK_CONTROLS_STYLE=Fusion
export DBUS_SESSION_BUS_ADDRESS=unix:path=/dev/null
cp tools/ControlPreview.qml share/plasma/plasmoids/local.mothership.stacks/contents/ui/{Fan.qml,FanRow.qml,Files.js} "$temp/"
SOURCE=../tools/TourFiles.cpp CXXFLAGS=-O1 \
    TEST_MODULE="Qt6Test Qt6PdfWidgets Qt6MultimediaWidgets Qt6Multimedia libarchive" \
    bash src-files/build.sh "$temp/files"
"$temp/files" "$temp"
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
"$temp/preview" "$temp" "$video"
