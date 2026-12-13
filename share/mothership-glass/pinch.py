# SPDX-License-Identifier: GPL-3.0-only
"""A non-exclusive evdev listener for Apple Magic Trackpad 2, 05ac:0265."""
import fcntl
import math
import os
from pathlib import Path
import selectors
import struct
import subprocess
import time

EVENT = struct.Struct("@llHHi")
SLOT, X, Y, TRACKING = 47, 53, 54, 57


def matches(entry):
    device = entry / "device"
    return ((device / "id/vendor").read_text().strip() == "05ac" and
            (device / "id/product").read_text().strip() == "0265" and
            "Magic Trackpad" in (device / "name").read_text())


def candidates():
    for entry in Path("/sys/class/input").glob("event[0-9]*"):
        try:
            if matches(entry):
                yield Path("/dev/input") / entry.name
        except OSError:
            continue


def abs_info(fd, axis):
    # Linux EVIOCGABS, struct input_absinfo.
    return struct.unpack("6i", fcntl.ioctl(fd, 0x80184540 + axis, bytes(24)))


def attach(path):
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    try:
        # Re-check the open device, as event numbers can change on reconnect.
        _, vendor, product, _ = struct.unpack("4H", fcntl.ioctl(fd, 0x80084502, bytes(8)))
        name = fcntl.ioctl(fd, 0x81004506, bytes(256))
        if (vendor, product) != (0x05ac, 0x0265) or b"Magic Trackpad" not in name:
            raise OSError("Unexpected device")
        current, _, maximum, *_ = abs_info(fd, SLOT)
        if maximum < 4:
            raise OSError("Fewer than five multitouch slots")
        def calibration(axis, width):
            _, low, high, _, _, res = abs_info(fd, axis)
            return (res if res > 0 else max(1, (high - low) / width)), high
        rx, right = calibration(X, 161)
        ry, _ = calibration(Y, 115)
        return fd, Pinch(current, rx, ry, right=right/rx)
    except Exception:
        os.close(fd)
        raise


class EdgeSwipe:
    """Two contacts moving left together from the physical right edge, in mm."""
    def __init__(self, right):
        self.right = right
        self.reset()

    def reset(self):
        self.origins = {}
        self.first = None
        self.paired = None
        self.blocked = False

    def frame(self, now, ids, x, y):
        if not ids:
            self.reset()
            return False
        if self.blocked or self.right is None:
            return False
        # Reject third fingers, lifting/replacing one contact, and a second
        # finger joining an established pointer motion. Rearm on full lift.
        if len(ids) > 2 or any(ids.get(i) != start[0] for i,start in self.origins.items()):
            self.blocked = True
            return False
        if not ids.keys() <= (x.keys() & y.keys()):
            return False
        if self.first is None:
            self.first = now
        if self.paired is None and now - self.first > .16:
            self.blocked = True
            return False
        for i, tracking in ids.items():
            self.origins.setdefault(i, (tracking, x[i], y[i]))
        if len(ids) < 2:
            return False
        if self.paired is None:
            self.paired = now
            edge = [self.right - start[1] for start in self.origins.values()]
            if min(edge) > 11 or max(edge) > 36:
                self.blocked = True
                return False
        age = now - self.first
        dx = [self.origins[i][1] - x[i] for i in ids]
        dy = [abs(self.origins[i][2] - y[i]) for i in ids]
        mean = sum(dx)/2
        if (age > .75 or age < 0 or min(dx) < -3 or max(dx)-min(dx) > 11
                or max(dy) > max(7, .65 * mean)):
            self.blocked = True
        elif now - self.paired >= .025 and min(dx) >= 12 and mean >= 16:
            self.blocked = True
            return True
        return False


class Pinch:
    def __init__(self, slot=0, rx=1, ry=1, right=None):
        self.edge = EdgeSwipe(right)
        self.action = None
        self.slot, self.rx, self.ry = slot, rx, ry
        self.x, self.y, self.ids = {}, {}, {}
        self.start = None
        self.done = False
        self.seen_five = False

    def event(self, sec, usec, kind, code, value):
        if kind == 3:  # EV_ABS
            if code == SLOT:
                self.slot = value
            elif code == TRACKING:
                if value < 0:
                    self.ids.pop(self.slot, None)
                else:
                    self.ids[self.slot] = value
            elif code == X:
                self.x[self.slot] = value / self.rx
            elif code == Y:
                self.y[self.slot] = value / self.ry
        elif kind == 0:
            if code == 3:  # SYN_DROPPED
                raise OSError("Resync required")
            if code == 0:
                return self.frame(sec + usec / 1e6)
        return False

    def frame(self, now):
        self.action = None
        if self.edge.frame(now, self.ids, self.x, self.y):
            self.action = "notifications"
            return True
        if not self.ids:
            self.done = False
        if len(self.ids) > 5:
            self.done = True
        if len(self.ids) != 5 or self.done:
            self.start = None
            return False
        if not self.ids.keys() <= (self.x.keys() & self.y.keys()):
            return False
        self.seen_five = True
        # RMS distance to the centroid ignores translation and rotation.
        cx = sum(self.x[i] for i in self.ids) / 5
        cy = sum(self.y[i] for i in self.ids) / 5
        radius = math.sqrt(sum((self.x[i]-cx)**2 + (self.y[i]-cy)**2
                               for i in self.ids) / 5)
        if self.start is None or self.start[0] != self.ids:
            self.start = (self.ids.copy(), now, radius)
            return False
        _, t0, initial = self.start
        if now - t0 > 1.8:
            self.done = True
        elif now - t0 >= 0.035 and initial - radius >= max(4.0, initial * 0.18):
            self.done = True  # One toggle per gesture, until all fingers lift.
            self.action = "dashboard"
            return True
        return False


# Plasma registers a widget action only once a global shortcut is initialized.
# An empty shortcut creates the action without binding a key. Repeat discovery
# after a shell restart or a dock rebuild rather than relying on a fixed ID.
ACTIVATE = """
(function () {
    var list = panels();
    for (var i = 0; i < list.length; ++i) {
        var widgets = list[i].widgets();
        for (var j = 0; j < widgets.length; ++j) {
            var widget = widgets[j];
            if (widget.type === "__PLUGIN__") {
                if (!widget.globalShortcut) widget.globalShortcut = "";
                print(String(widget.id));
                return;
            }
        }
    }
})();
"""


PLUGINS = {"dashboard":"org.kde.plasma.kickerdash",
           "notifications":"local.mothership.notificationgesture"}


def trigger(action):
    script = ACTIVATE.replace("__PLUGIN__", PLUGINS[action])
    try:
        locked = subprocess.check_output(
            ["/usr/bin/qdbus6", "org.freedesktop.ScreenSaver", "/ScreenSaver",
             "org.freedesktop.ScreenSaver.GetActive"], timeout=2)
        if locked.strip() != b"false":
            return False
        widget = subprocess.check_output(
            ["/usr/bin/qdbus6", "org.kde.plasmashell", "/PlasmaShell",
             "org.kde.PlasmaShell.evaluateScript", script], timeout=2, text=True).strip()
        if not widget.isdecimal():
            if action == "dashboard":
                print("No Application Dashboard widget found on a panel.")
            return False
        subprocess.run(["/usr/bin/dbus-send", "--session", "--print-reply",
                        "--dest=org.kde.kglobalaccel", "/component/plasmashell",
                        "org.kde.kglobalaccel.Component.invokeShortcut", f"string:activate widget {widget}"],
                       stdout=subprocess.DEVNULL, timeout=2, check=True)
        return True
    except (OSError, subprocess.SubprocessError) as error:
        print("Plasma action unavailable:", action, error)
        return False


def main():
    poll = selectors.DefaultSelector()
    opened = set()
    next_scan = last = 0
    reported_five = reported_action = False
    while True:
        if time.monotonic() >= next_scan:
            for path in candidates():
                if path in opened:
                    continue
                try:
                    fd, detector = attach(path)
                except OSError:
                    continue
                poll.register(fd, selectors.EVENT_READ, (path, detector))
                opened.add(path)
                print("Listening on Magic Trackpad", path.name)
            next_scan = time.monotonic() + 3
        for key, _ in poll.select(max(0, next_scan - time.monotonic())):
            path, detector = key.data
            try:
                data = os.read(key.fd, EVENT.size * 128)
                if not data:
                    raise OSError("Detached")
                for event in EVENT.iter_unpack(data):
                    activate = detector.event(*event)
                    if detector.seen_five and not reported_five:
                        print("Five contacts confirmed.")
                        reported_five = True
                    if activate and time.monotonic() - last > 0.65:
                        last = time.monotonic()
                        if trigger(detector.action) and detector.action == "dashboard" and not reported_action:
                            print("First pinch sent to Application Dashboard.")
                            reported_action = True
            except BlockingIOError:
                continue
            except OSError:
                poll.unregister(key.fd)
                os.close(key.fd)
                opened.remove(path)
                print("Released", path.name)


if __name__ == "__main__":
    main()
