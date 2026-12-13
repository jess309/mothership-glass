#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-only
# Add the piano trio to the silent 38-second master produced by preview.sh.
set -euo pipefail
if (( $# != 3 )); then
    echo "Usage: $0 silent.mp4 GeneralUser-GS.sf2 tour.mp4" >&2
    exit 2
fi
temp="$(mktemp -d)"
trap 'rm -rf -- "$temp"' EXIT
python3 -B "$(dirname "$0")/lounge.py" "$temp/trio.mid"
fluidsynth -ni -F "$temp/trio.wav" -r 48000 -g 0.65 -C no -R yes \
    -o synth.reverb.room-size=0.57 -o synth.reverb.damp=0.55 -o synth.reverb.level=0.48 \
    "$2" "$temp/trio.mid"
# Preserve every video frame. The last arpeggio rings out over the loop point.
ffmpeg -hide_banner -loglevel error -n -i "$1" -i "$temp/trio.wav" \
    -map 0:v:0 -map 1:a:0 -map_metadata -1 -c:v copy \
    -af 'highpass=f=30,volume=13.8dB,afade=t=out:st=35.5:d=2.45,alimiter=limit=0.8:level=0:latency=1' \
    -c:a aac -b:a 192k -ar 48000 -t 38 -movflags +faststart \
    -metadata title="Mothership Glass • Desktop tour" \
    -metadata comment="Original piano trio score performed with GeneralUser GS by S. Christian Collins." "$3"
