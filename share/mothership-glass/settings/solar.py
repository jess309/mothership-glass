# SPDX-License-Identifier: GPL-3.0-only
"""Local sunrise and sunset for the current desktop user's IANA time zone."""
import calendar
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from functools import lru_cache
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError, TZPATH

UNIT = "mothership-solar.service"
UTC = timezone.utc


@dataclass(frozen=True)
class Location:
    zone: ZoneInfo
    latitude: float
    longitude: float

    @property
    def city(self):
        return self.zone.key.split("/")[-1].replace("_", " ")


def zone_name():
    # Honor the session's TZ override, including a path to a zoneinfo file.
    # Never infer a city from a UTC offset shared by many different zones.
    name = os.environ.get("TZ", "").lstrip(":")
    if not name:
        local = Path("/etc/localtime")
        if local.is_symlink():
            name = str(local.resolve())
        else:
            from PyQt6.QtCore import QTimeZone
            name = bytes(QTimeZone.systemTimeZoneId()).decode()
    if name.startswith("/"):
        for base in TZPATH:
            if Path(name).is_relative_to(base):
                return str(Path(name).relative_to(base))
    return name


def degrees(value, digits):
    whole = int(value[1:digits+1])
    minutes = int(value[digits+1:digits+3])
    seconds = int(value[digits+3:] or "0")
    return (whole + minutes / 60 + seconds / 3600) * (-1 if value[0] == "-" else 1)


@lru_cache(maxsize=8)
def reference(name):
    try:
        zone = ZoneInfo(name)
    except (ValueError, ZoneInfoNotFoundError):
        raise ValueError("Choose a named time zone in KDE Date & Time to use Automatic.") from None
    for base in map(Path, TZPATH):
        path = base / name
        if not path.is_file():
            continue
        coordinates = {}
        for table in ("zone.tab", "zone1970.tab"):
            if not (base / table).is_file():
                continue
            for line in (base / table).read_text().splitlines():
                if not line or line.startswith("#"):
                    continue
                _, point, key, *_ = line.split("\t")
                coordinates.setdefault(key, point)
        # Prefer a city's own entry over any shared or linked zone.
        key = name
        if key not in coordinates:
            real = path.resolve()
            if real.is_relative_to(base.resolve()):
                key = str(real.relative_to(base.resolve()))
        if key not in coordinates and (base / "tzdata.zi").is_file():
            for line in (base / "tzdata.zi").read_text().splitlines():
                fields = line.split()
                if len(fields) >= 3 and fields[0] in ("L", "Link") and fields[2] == name:
                    key = fields[1]
                    break
        point = re.fullmatch(r"([+-]\d{4}(?:\d{2})?)([+-]\d{5}(?:\d{2})?)", coordinates.get(key, ""))
        if point:
            return Location(zone if key == name else ZoneInfo(key), degrees(point[1], 2), degrees(point[2], 3))
    raise ValueError("This time zone has no reference city. Choose a city-based time zone in KDE Date & Time.")


def daylight(instant, place):
    """NOAA solar position, including refraction at the apparent horizon.
    https://gml.noaa.gov/grad/solcalc/solareqns.PDF
    """
    utc = instant.astimezone(UTC)
    minutes = utc.hour * 60 + utc.minute + utc.second / 60
    year = 366 if calendar.isleap(utc.year) else 365
    g = math.tau / year * (utc.timetuple().tm_yday - 1 + minutes / 1440 - .5)
    c, s = math.cos, math.sin
    correction = 229.18 * (.000075 + .001868*c(g) - .032077*s(g) - .014615*c(2*g) - .040849*s(2*g))
    decl = (.006918 - .399912*c(g) + .070257*s(g) - .006758*c(2*g) + .000907*s(2*g)
            - .002697*c(3*g) + .00148*s(3*g))
    angle = math.radians((minutes + correction) / 4 + place.longitude - 180)
    lat = math.radians(place.latitude)
    return s(lat)*s(decl) + c(lat)*c(decl)*c(angle) >= math.cos(math.radians(90.833))


def today(now, place):
    """Find changes within one local calendar day, including 23/25-hour days."""
    start = now.astimezone(place.zone).replace(hour=0, minute=0, second=0, microsecond=0, fold=0)
    end = (start + timedelta(days=1)).astimezone(UTC)
    left = start.astimezone(UTC)
    light = daylight(left, place)
    events = []
    while left < end:
        right = min(end, left + timedelta(minutes=10))
        if daylight(right, place) != light:
            low, high = left, right
            while (high - low).total_seconds() > 1:
                mid = low + (high - low) / 2
                if daylight(mid, place) == light:
                    low = mid
                else:
                    high = mid
            light = not light
            events.append((light, high.astimezone(place.zone)))
        left = right
    return events


def schedule():
    place = reference(zone_name())
    now = datetime.now(UTC)
    return place, daylight(now, place), today(now, place)


def unit_text():
    def quote(path):
        text = str(path)
        if any(ord(ch) < 32 for ch in text):
            raise ValueError("Invalid Mothership installation path.")
        return '"' + text.replace('\\', '\\\\').replace('"', '\\"').replace('%', '%%').replace('$', '$$') + '"'
    python = Path(sys.executable)
    alias = python.with_name("python3")
    if alias.is_file() and alias.samefile(python):
        python = alias
    return f"""# Managed by Mothership Glass
[Unit]
Description=Mothership sunrise and sunset appearance
PartOf=graphical-session.target
After=plasma-plasmashell.service

[Service]
ExecStart={quote(python)} -B {quote(Path(__file__).resolve())}
Restart=on-failure
RestartSec=30
Slice=background.slice

[Install]
WantedBy=graphical-session.target
"""


def configure(enabled, config):
    """Install only for the user who chose Automatic. Leave other units alone."""
    path = config / "systemd/user" / UNIT
    body = unit_text()
    if path.is_symlink() or (path.exists() and path.read_text() != body):
        if not enabled:
            return
        raise RuntimeError(f"{UNIT} belongs to another installation. It was left unchanged.")

    def systemctl(*args):
        result = subprocess.run(["systemctl", "--user", *args], text=True, capture_output=True, timeout=15)
        if result.returncode:
            raise RuntimeError(result.stderr.strip() or "Could not update automatic appearance.")

    if enabled:
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            with path.open("x") as file:
                file.write(body)
        systemctl("daemon-reload")
        systemctl("enable", "--now", UNIT)
    elif path.exists():
        systemctl("disable", "--now", UNIT)
        path.unlink()
        systemctl("daemon-reload")


def sync(light):
    from PyQt6.QtCore import QLockFile
    import backend as b
    b.STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    lock = QLockFile(str(b.STATE / "apply.lock"))
    if not lock.tryLock():
        return False
    try:
        if b.PENDING.exists():
            return False
        live = b.current(appearance_only=True)
        if not live["values"]["automatic"]:
            return False
        if live["values"]["light"] != light:
            b.save(live, {"light": light}, scheduled=True)
        return True
    finally:
        lock.unlock()


def run():
    # Sample the wall clock after login, wake, travel and clock corrections.
    # Only contact Plasma at a transition or when a previous attempt failed.
    last = error = None
    while True:
        try:
            place = reference(zone_name())
            key = (place, daylight(datetime.now(UTC), place))
            if key != last and sync(key[1]):
                last = key
            error = None
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
            if str(exc) != error:
                error = str(exc)
                print(error, file=sys.stderr, flush=True)
        time.sleep(30)


if __name__ == "__main__":
    run()
