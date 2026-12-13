#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Write the tour's original 80 bpm piano trio score as a type-0 MIDI file."""

import random
import struct
import sys
from pathlib import Path

PPQ = 480
KEYS, MELODY, BASS, BRUSHES = 0, 1, 2, 9

# Twelve three-second bars. Each change has a bass note and a piano voicing.
# The first eight bars develop the opening figure, then a turnaround leads
# to a two-bar cadence as Control Center opens and the desktop turns light.
CHANGES = [
    [(39, (55, 62, 65, 70))],                       # Ebmaj9
    [(36, (51, 58, 62, 67))],                       # Cm9
    [(29, (56, 60, 63, 67))],                       # Fm9
    [(34, (53, 56, 62, 67))],                       # Bb13
    [(31, (55, 58, 62, 65))],                       # Ebmaj9/G
    [(32, (55, 60, 63, 70))],                       # Abmaj9
    [(31, (53, 58, 61, 65)), (36, (52, 58, 61, 67))],  # Gm7b5 C7b9
    [(29, (51, 56, 60, 67))],                       # Fm9
    [(38, (53, 56, 60, 65)), (31, (53, 59, 63, 68))],  # Dm7b5 G7alt
    [(36, (51, 58, 62, 67)), (29, (51, 57, 62, 67))],  # Cm9 F13
    [(29, (51, 56, 60, 67)), (34, (53, 56, 62, 67))],  # Fm9 Bb13
    [(27, (51, 55, 60, 65))],                       # Eb6/9
]

# Right hand, in beats from the start of each bar. A late eighth gives the
# melody its lilt. Leave air for the brushes and the piano's natural decay.
# Each tuple is (beat, pitch, length, velocity).
TUNE = [
    [(0, 70, .52, 61), (.62, 74, .34, 54), (1.03, 77, 1.27, 67),
     (2.63, 75, .36, 57), (3.04, 74, .65, 54)],
    [(.04, 70, 1.30, 58), (1.62, 67, .35, 48), (2.03, 63, .75, 54),
     (3.60, 67, .33, 48)],
    [(.03, 68, .91, 59), (1.60, 72, .32, 50), (2.02, 75, 1.08, 63),
     (3.61, 74, .36, 49)],
    [(.01, 72, 1.16, 60), (1.59, 70, .38, 52), (2.02, 67, .57, 51),
     (3.03, 65, .46, 47)],
    [(.02, 63, .91, 52), (1.62, 70, .29, 52), (2.02, 74, .48, 58),
     (2.61, 77, .41, 61), (3.05, 79, .85, 66)],
    [(.04, 82, 1.45, 65), (1.63, 79, .31, 54), (2.05, 75, .77, 59),
     (3.62, 72, .25, 48)],
    [(.03, 73, .83, 60), (1.18, 70, .42, 50), (1.65, 67, .32, 51),
     (2.05, 64, .72, 57), (3.04, 67, .58, 53), (3.65, 70, .30, 48)],
    [(.03, 68, 1.50, 61), (2.60, 72, .34, 54), (3.03, 75, .68, 57)],
    [(.02, 77, .92, 62), (1.63, 74, .32, 50), (2.05, 71, .89, 60),
     (3.02, 68, .36, 54), (3.60, 67, .31, 49)],
    [(.04, 70, .81, 59), (1.61, 74, .31, 53), (2.03, 77, .51, 62),
     (2.63, 79, .33, 54), (3.04, 81, .66, 61)],
    [(.01, 80, .90, 62), (1.04, 77, .52, 55), (1.61, 75, .37, 49),
     (2.04, 74, .78, 58), (3.06, 70, .76, 51)],
    [(.04, 67, 2.06, 55), (.65, 70, 1.81, 45), (1.05, 72, 1.73, 43),
     (1.66, 77, 1.79, 47), (2.09, 79, 2.10, 50), (2.70, 82, 1.75, 43)],
]


def varlen(number):
    data = [number & 127]
    while number >= 128:
        number >>= 7
        data.insert(0, 128 | (number & 127))
    return bytes(data)


def score():
    rng = random.Random(80)
    events = [(0, b'\xff\x51\x03' + (750000).to_bytes(3, 'big'))]
    for channel, preset, volume, pan, room in [
        (KEYS, 0, 93, 56, 43), (MELODY, 0, 105, 68, 50),
        (BASS, 32, 82, 61, 17), (BRUSHES, 40, 65, 73, 34),
    ]:
        events.append((0, bytes([0xc0 + channel, preset])))
        for control, value in [(7, volume), (10, pan), (91, room), (93, 0)]:
            events.append((0, bytes([0xb0 + channel, control, value])))

    def play(channel, beat, pitch, duration, velocity):
        start = round((beat + .04 + rng.uniform(-.012, .012)) * PPQ)
        events.append((start, bytes([0x90 + channel, pitch, velocity])))
        events.append((start + round(duration * PPQ), bytes([0x80 + channel, pitch, 0])))

    for bar, (chords, notes) in enumerate(zip(CHANGES, TUNE, strict=True)):
        base = 4 * bar
        last = bar == len(CHANGES) - 1
        for beat, key, length, velocity in notes:
            play(MELODY, base + beat, key, length, velocity)
        for half, (root, chord) in enumerate(chords):
            beat = base + 2 * half
            play(BASS, beat, root, 3.8 if last else 1.62, 66 if half == 0 else 59)
            for i, key in enumerate(chord):
                play(KEYS, beat + .022 * i, key, 4.28 if last else 1.36, 44 + i * 2)
        if last:
            play(BRUSHES, base, 51, 2, 37)
            break
        if len(chords) == 1:
            fifth = chords[0][0] + 7
            play(BASS, base + 2.02, fifth if fifth < 42 else fifth - 12, 1.23, 56)
            for i, key in enumerate(chords[0][1][1:]):
                play(KEYS, base + (2.61 if bar % 2 == 0 else 2.04) + .016 * i, key, .75, 41 + i)
        if bar in (2, 3, 5, 7, 9, 10):
            target = CHANGES[bar + 1][0][0]
            play(BASS, base + 3.56, target + 1, .35, 46)
        for quarter in range(4):
            beat = base + quarter
            play(BRUSHES, beat, 51, .49, rng.randint(33, 42))
            if quarter % 2:
                play(BRUSHES, beat, 44, .39, 41)
                play(BRUSHES, beat + .02, 38, .36, rng.randint(32, 41))
                play(BRUSHES, beat + .62, 51, .26, 27)
            else:
                play(BRUSHES, beat, 40, .85, 33)
                play(BRUSHES, beat, 36, .4, 26)

    track = bytearray()
    previous = 0
    for tick, event in sorted(events):
        track.extend(varlen(tick - previous) + event)
        previous = tick
    track.extend(b'\x00\xff\x2f\x00')
    return struct.pack('>4sIHHH4sI', b'MThd', 6, 0, 1, PPQ, b'MTrk', len(track)) + track


if __name__ == '__main__':
    Path(sys.argv[1]).write_bytes(score())
