# SPDX-License-Identifier: GPL-3.0-only
"""Bounded, single-request action worker. Arguments arrive through stdin."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import uuid
from datetime import date, datetime, timedelta
from PyQt6.QtCore import QCoreApplication, QSettings, QStandardPaths

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from assistant_actions import allowed, settings
from themes import DATA

DOCUMENTS = set(".txt .md .rst .csv .tsv .json .pdf .docx .xlsx .pptx .odt .ods .odp .ics".split())
FOLDERS = {"Documents": "Documents", "Downloads": "Download", "Desktop": "Desktop",
           "Music": "Music", "Pictures": "Pictures", "Videos": "Movies"}
ROOTS = ("Documents", "Downloads", "Desktop")


def folder(name):
    name = name.title()
    if name not in FOLDERS:
        raise ValueError("Choose a standard user folder.")
    prop = getattr(QStandardPaths.StandardLocation, FOLDERS[name] + "Location")
    path = Path(QStandardPaths.writableLocation(prop))
    if not path.is_absolute() or path.resolve() in (Path.home(), Path("/")) or not path.is_dir():
        raise ValueError("This folder is unavailable.")
    return path.resolve()


def checked_file(target):
    parts = target.split("/")
    if len(parts) < 2 or parts[0] not in ROOTS or any(not x or x.startswith(".") for x in parts):
        raise ValueError("Select an exact document path returned by find.")
    root = folder(parts[0])
    path = root.joinpath(*parts[1:])
    if (path.resolve() != path or not path.is_file() or path.suffix.lower() not in DOCUMENTS
            or path.stat().st_size > 16000000 or os.access(path, os.X_OK)):
        raise ValueError("Unsupported, linked, executable or oversized document.")
    return path


def find(query, day):
    hits = []
    start = time.monotonic()
    words = query.lower().split()
    count = 0
    for name in ROOTS:
        try:
            root = folder(name)
        except ValueError:
            continue
        for base, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if not d.startswith(".") and d not in
                       ("node_modules", "__pycache__", "venv") and not (Path(base) / d).is_symlink()]
            for filename in files:
                if filename.startswith(".") or not all(word in filename.lower() for word in words):
                    continue
                path = Path(base) / filename
                if path.is_symlink() or not path.is_file():
                    continue
                try:
                    stamp = datetime.fromtimestamp(path.stat().st_mtime)
                except OSError:
                    continue
                if day and stamp.date() != date.fromisoformat(day):
                    continue
                hits.append((stamp.isoformat(timespec="minutes"), name + "/" + str(path.relative_to(root))))
            count += len(files) + 1
            if count > 60000 or time.monotonic() - start > 4:
                break
    return {"newest_first": sorted(hits, reverse=True)[:30],
            "partial": count > 60000 or time.monotonic() - start > 4}


def document(path):
    ext = path.suffix.lower()
    if ext == ".pdf":
        return run(["pdftotext", "-f", "1", "-l", "100", str(path), "-"])[:512000]
    if ext in (".docx", ".xlsx", ".pptx", ".odt", ".ods", ".odp"):
        import zipfile
        from xml.etree import ElementTree
        names = re.compile(r"(?:content|word/document|ppt/slides/slide\d+|xl/(?:sharedStrings|worksheets/sheet\d+))\.xml")
        pieces, strings, size = [], [], 0
        with zipfile.ZipFile(path) as z:
            for member in sorted(z.infolist(), key=lambda i: i.filename):
                if not names.fullmatch(member.filename):
                    continue
                size += member.file_size
                if size > 16000000:
                    raise ValueError("Document expands beyond the size limit.")
                data = z.read(member)
                if b"<!DOCTYPE" in data or b"<!ENTITY" in data:
                    raise ValueError("Unsupported document markup.")
                root = ElementTree.fromstring(data)
                if member.filename == "xl/sharedStrings.xml":
                    strings = ["".join(el.itertext()) for el in root]
                elif member.filename.startswith("xl/worksheets"):
                    pieces.append(member.filename)
                    for row in root.iterfind(".//{*}row"):
                        cells = []
                        for cell in row.findall("{*}c"):
                            value = cell.findtext("{*}v") or "".join(cell.itertext())
                            if cell.get("t") == "s" and value.isdecimal() and int(value) < len(strings):
                                value = strings[int(value)]
                            cells.append(value)
                        pieces.append("\t".join(cells))
                else:
                    pieces.extend("".join(el.itertext()) for el in root.iterfind(".//{*}p"))
        return "\n".join(pieces)[:512000]
    with path.open("rb") as f:
        return f.read(512000).decode("utf-8-sig", errors="replace")


def calendar(target, day):
    if target:
        path = checked_file(target)
    else:
        path = Path(settings().value("calendar", "", type=str))
    if (path.suffix.lower() != ".ics" or not path.is_absolute() or path.resolve() != path
            or not path.is_file() or path.stat().st_size > 16000000):
        raise ValueError("Select a local .ics calendar in ChatGPT settings or specify one from find.")
    sys.path.append(str(DATA / "mothership-glass/calendar-libs"))
    try:
        import icalendar
        import recurring_ical_events
    except ImportError:
        raise ValueError("Install the optional recurring-ical-events calendar reader.")
    when = date.fromisoformat(day) if day else date.today()
    start = datetime.combine(when, datetime.min.time()).astimezone()
    end = datetime.combine(when + timedelta(days=1), datetime.min.time()).astimezone()
    events = recurring_ical_events.of(icalendar.Calendar.from_ical(path.read_bytes())).between(start, end)
    def local(value):
        return (value.astimezone().isoformat(timespec="minutes") if isinstance(value, datetime)
                else value.isoformat())
    rows = []
    for item in events:
        if item.get("STATUS") == "CANCELLED":
            continue
        rows.append({"start": local(item.start), "end": local(item.end),
                     "busy": item.get("TRANSP") != "TRANSPARENT", "title": str(item.get("SUMMARY", ""))[:150]})
    return {"local_day": when.isoformat(), "calendar": path.name, "events": sorted(rows, key=lambda r:r["start"])[:75],
            "partial": len(rows) > 75, "source": "Selected calendar file only. Live availability unverified."}


def save(action, target, text, subject):
    if not text.strip():
        raise ValueError("Include the draft or note text.")
    if action == "draft":
        from email.message import EmailMessage
        if target and not re.fullmatch(r"[\w.+-]+@[\w.-]+\.\w+", target):
            raise ValueError("Use one recipient address or leave it blank.")
        message = EmailMessage()
        message["To"] = target
        message["Subject"] = subject
        message["X-Unsent"] = "1"
        message.set_content(text)
        data = message.as_bytes()
        name = "Unsent draft.eml"
    else:
        if not re.fullmatch(r"[\w -]{1,90}", target):
            raise ValueError("Use a simple note title.")
        name, data = target + ".txt", text.encode()
    parent = folder("Documents") / "Aster"
    parent.mkdir(mode=0o700, exist_ok=True)
    if parent.is_symlink():
        raise ValueError("Linked folder refused.")
    file = parent / (datetime.now().strftime("%Y%m%d-%H%M%S-%f ") + name)
    with open(file, "xb", opener=lambda p, flags: os.open(p, flags, 0o600)) as stream:
        stream.write(data)
    return "Saved Documents/Aster/" + file.name


def run(argv):
    return subprocess.run(argv, capture_output=True, timeout=6, check=True,
                          text=True, errors="replace").stdout.strip()


def plasma(action, target, text):
    runtime = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.RuntimeLocation)
    if not runtime:
        raise ValueError("Desktop runtime unavailable.")
    file = Path(runtime) / "mothership-controls.ini"
    store = QSettings(str(file), QSettings.Format.IniFormat)
    key = uuid.uuid4().hex
    request = dict(id=key, action=action, target=target, text=text, expires=int(time.time()*1000) + 4000)
    store.setValue("request", json.dumps(request))
    store.sync()
    try:
        for _ in range(55):
            time.sleep(.1)
            store.sync()
            if store.value("token") == key:
                return store.value("result", "", type=str)
    finally:
        if store.value("token") == key:
            store.remove("result")
            store.remove("token")
        if store.value("request") == json.dumps(request):
            store.remove("request")
        store.sync()
    raise ValueError("Control Center did not confirm the request. Check its installation and current state.")


def apps(target, launch):
    from gi.repository import Gio
    choices = {a.get_id(): a for a in Gio.AppInfo.get_all() if a.should_show() and a.get_id()}
    match = target.casefold()
    if launch:
        exact = [a for key, a in choices.items() if match in (key.casefold(), a.get_name().casefold())]
        if len(exact) != 1 or not match:
            raise ValueError("Use apps to find a unique exact application name.")
        if not exact[0].launch([], None):
            raise ValueError("Launch declined by the desktop.")
        return "Launch requested for " + exact[0].get_name()
    return sorted((a.get_name(), k) for k, a in choices.items()
                  if match in (a.get_name() + " " + k).casefold())[:50]


def dispatch(args):
    action, target, text = (args.get(k, "") for k in ("action", "target", "text"))
    if action == "volume":
        sink = "@DEFAULT_AUDIO_SINK@"
        if target in ("mute", "unmute"):
            run(["wpctl", "set-mute", sink, "1" if target == "mute" else "0"])
        elif target:
            if not re.fullmatch(r"\d{1,3}%?", target) or int(target.rstrip("%")) > 100:
                raise ValueError("Choose a speaker volume from 0 to 100.")
            run(["wpctl", "set-volume", sink, target.rstrip("%") + "%"])
        return run(["wpctl", "get-volume", sink]) + " (1.00 means 100%)"
    if action == "media":
        operation = {"play": "Play", "pause": "Pause", "next": "Next", "previous": "Previous"}.get(target)
        if not operation:
            raise ValueError("Unsupported media action.")
        import dbus
        bus = dbus.SessionBus()
        players = [s for s in bus.list_names() if s.startswith("org.mpris.MediaPlayer2.")]
        for player in players:
            obj = bus.get_object(player, "/org/mpris/MediaPlayer2")
            interface = "org.mpris.MediaPlayer2.Player"
            state = obj.Get(interface, "PlaybackStatus", dbus_interface="org.freedesktop.DBus.Properties")
            if state == "Playing" or len(players) == 1:
                obj.get_dbus_method(operation, interface)()
                return "Media request delivered."
        raise ValueError("No unambiguous media player.")
    if action in ("focus", "window", "windows"):
        return plasma(action, target, text)
    if action in ("launch", "apps"):
        return apps(target, action == "launch")
    if action in ("open_file", "folder", "open_url"):
        destination = (folder(target) if action == "folder" else
                       checked_file(target) if action == "open_file" else target)
        from gi.repository import Gio
        uri = destination.as_uri() if isinstance(destination, Path) else destination
        if not Gio.AppInfo.launch_default_for_uri(uri, None):
            raise ValueError("No default handler.")
        return "Desktop accepted the open request."
    if action == "find":
        return find(target, args.get("date"))
    if action == "read":
        data = document(checked_file(target))
        offset = args.get("offset", 0)
        return {"text": data[offset:offset+8500], "available_characters": len(data), "extraction_limit": 512000}
    if action == "calendar":
        return calendar(target, args.get("date"))
    if action in ("draft", "note"):
        return save(action, target, text, args.get("subject", ""))
    if action.startswith("app_"):
        from assistant_access import interact
        return interact(action, target, text)
    raise ValueError("Unsupported action.")


if __name__ == "__main__":
    import resource
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    app = QCoreApplication([])
    try:
        request = json.loads(sys.stdin.readline(60000))
        allowed(request)
        result = dispatch(request)
        print(json.dumps(dict(ok=True, result=json.dumps(result, ensure_ascii=False) if not isinstance(result, str) else result)))
    except Exception as exc:
        reason = str(exc) if type(exc) is ValueError else "Action unavailable. Check the application or file."
        print(json.dumps(dict(ok=False, result=reason[:400])))
