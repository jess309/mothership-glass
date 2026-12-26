# SPDX-License-Identifier: GPL-3.0-only
"""Explicit, per-user actions. Never discover accounts or import machine settings."""
import os
from pathlib import Path
import re
import shutil
import sys
from urllib.parse import urlsplit

import backend as b
import screenshots as accel
from themes import CONFIG, DATA, ROOTS

MARK = "# Managed by Mothership Glass"
APPLE = {
    "music": ("Apple Music", "multimedia-player", "AudioVideo;Audio;Music;Player;"),
    "photos": ("iCloud Photos", "folder-pictures", "Graphics;Photography;"),
    "notes": ("Apple Notes", "mothership-notes", "Office;"),
}
APPS = DATA / "applications"
FILES = "mothership-files.desktop"
WALLPAPERS = Path(__file__).resolve().parent.parent / "wallpapers"


def path_for(key):
    if key == "picker":
        return CONFIG / "systemd/user/plasma-xdg-desktop-portal-kde.service.d/80-mothership-preview.conf"
    if key == "airplay":
        return CONFIG / "pipewire/pipewire.conf.d/50-mothership-raop.conf"
    if key == "steam":
        return CONFIG / "systemd/user/steam-games-menu.path"
    if key == "files":
        return APPS / FILES
    if key in APPLE or key in ("nextcloud", "guake"):
        return APPS / ("local.mothership." + key + ".desktop")
    raise ValueError("Unknown integration")


def owned(key):
    p = path_for(key)
    mark = "# Managed by steam-games-menu.py (Mothership)" if key == "steam" else MARK
    if p.is_symlink() or not p.is_file():
        return False
    try:
        with p.open("rb") as f:
            return mark.encode() in f.read(256).splitlines()[:2]
    except OSError:
        return False


def quote_exec(path):
    """Quote one absolute path for both Exec argument and desktop file escaping."""
    if not Path(path).is_absolute() or any(ord(ch) < 32 for ch in str(path)):
        raise ValueError("Use an absolute application path without control characters.")
    value = str(path).replace("%", "%%")
    for ch in ('\\', '"', '`', '$'):
        value = value.replace(ch, '\\' + ch)
    return '"' + value.replace('\\', '\\\\') + '"'


def apple_entry(key):
    title, icon, categories = APPLE[key]
    helper = next((path for path in (DATA / "mothership-glass/mothership-webapp",
                                     Path("/usr/bin/mothership-webapp"))
                   if path.is_file() and os.access(path, os.X_OK)), None)
    if not helper:
        raise RuntimeError("Install the current Mothership package or run tools/install-settings.py --web-apps.")
    command = quote_exec(helper)
    # Reuse existing artwork without touching the old launchers or browser data.
    previous = "org.chromium.Chromium." + title.replace(" ", "")
    if (DATA / "icons/hicolor/256x256/apps" / (previous + ".png")).is_file():
        icon = previous
    return (f"Name={title}\nExec={command} {key}\nIcon={icon}\nCategories={categories}\n"
            f"StartupWMClass=local.mothership.{key}\nKeywords=Apple;iCloud;{key.title()};\n")


def nextcloud_entry(site):
    # Only an HTTPS origin and an optional plain deployment path are
    # accepted. No credentials, shell syntax, Exec field codes or tokens.
    parts = urlsplit(site)
    if (not re.fullmatch(r"https://[a-zA-Z0-9.-]+(?::[0-9]{1,5})?(?:/[a-zA-Z0-9._~/-]*)?", site)
            or not parts.hostname or parts.port == 0):
        raise ValueError("Use an HTTPS hostname with an optional port and simple path. Leave out sign-in details.")
    address = site.rstrip("/") + "/"
    command = None
    for browser in ("google-chrome-stable", "google-chrome", "chromium", "chromium-browser"):
        if shutil.which(browser):
            command = browser + " --app=" + address
            break
    if not command and shutil.which("flatpak"):
        for ident in ("com.google.Chrome", "org.chromium.Chromium"):
            if any((root / "applications" / (ident + ".desktop")).is_file() for root in ROOTS):
                command = "flatpak run " + ident + " --app=" + address
                break
    if not command:
        if not shutil.which("xdg-open"):
            raise RuntimeError("Install xdg-utils or a Chromium browser.")
        command = "xdg-open " + address
    return f"Name=Nextcloud\nExec={command}\nIcon=folder-cloud\nCategories=Network;\n"


def picker_config():
    if not Path("/usr/lib/systemd/user/plasma-xdg-desktop-portal-kde.service").is_file():
        raise RuntimeError("Install the KDE file chooser portal and its systemd user service.")
    plugin = Path("generic/libmothershippreview.so")
    folder = next((root for root in (Path("/usr/lib/mothership-glass/portal"), DATA/"mothership-glass/portal")
                   if (root/plugin).is_file()), None)
    if not folder or not any(os.access(p,os.X_OK) for p in
                             ("/usr/bin/mothership-quicklook", DATA/"dolphin/quicklook/quicklook")):
        raise RuntimeError("Install the complete Mothership Glass package for file picker previews.")
    value = str(folder)
    if any(c in value for c in ('"', chr(92), chr(10), chr(13), ":")) or not folder.is_absolute():
        raise RuntimeError("Unsupported plugin directory.")
    value = value.replace("%","%%")
    return (MARK + '\n[Service]\nEnvironment="QT_PLUGIN_PATH=' + value +
            '"\nEnvironment="QT_QPA_GENERIC_PLUGINS=mothershippreview"\n')


def entry(key, site):
    if key == "picker":
        return picker_config()
    if key == "airplay":
        if not any(Path("/usr/lib").glob("pipewire-*/libpipewire-module-raop-discover.so")):
            raise RuntimeError("Install PipeWire’s RAOP discovery module (pipewire-zeroconf on Arch).")
        for root in (CONFIG, Path("/etc"), Path("/usr/share")):
            for conf in (root / "pipewire/pipewire.conf.d").glob("*.conf"):
                if "libpipewire-module-raop-discover" in conf.read_text(errors="replace"):
                    raise RuntimeError("An existing PipeWire configuration already mentions RAOP discovery.")
        return MARK + "\ncontext.modules = [ { name = libpipewire-module-raop-discover flags = [ ifexists nofail ] } ]\n"
    if key == "files":
        source = next((root / "applications" / FILES for root in ROOTS[1:]
                       if (root / "applications" / FILES).is_file()), None)
        if not source:
            raise RuntimeError("Install Mothership Files first.")
        return MARK + "\n" + source.read_text().replace("Icon=mothership-files\n", "Icon=system-file-manager\n")
    if key == "guake":
        if not shutil.which("guake"):
            raise RuntimeError("Install Guake first.")
        if not accel.call(accel.SERVICE, "globalShortcutAvailable", "(ai)s", 4,
                          *accel.stroke(accel.QKeySequence("F12")[0].toCombined()), ""):
            raise RuntimeError("F12 is already in use. Check System Settings → Shortcuts.")
        body = ("Name=Guake\nExec=guake --toggle-visibility\nNoDisplay=true\nStartupNotify=false\n"
                "X-KDE-GlobalAccel-CommandShortcut=true\nX-KDE-Shortcuts=F12\n")
    elif key in APPLE:
        body = apple_entry(key)
    elif key == "nextcloud":
        body = nextcloud_entry(site)
    else:
        raise ValueError("Unknown integration")
    return f"[Desktop Entry]\n{MARK}\nType=Application\nTerminal=false\n{body}"


def configure(key, enable, site=""):
    p = path_for(key)
    managed = owned(key)
    if p.is_symlink() or (p.exists() and not managed):
        raise RuntimeError("An existing file belongs to another setup. It was left unchanged.")
    if managed == enable:
        raise RuntimeError("This integration changed. Reload settings.")
    if key == "steam":
        if enable and not shutil.which("flatpak"):
            raise RuntimeError("Install Flatpak and Steam first.")
        b.run(sys.executable, "-B", str(b.HERE / "steam-games-menu.py"), "--install" if enable else "--remove")
        return
    if enable:
        body = entry(key, site)
        p.parent.mkdir(parents=True, exist_ok=True)
        # Exclusive creation keeps other launchers safe even if the directory
        # changes between the ownership check and the write.
        with open(p, "x", opener=lambda name, flags: os.open(name, flags, 0o600)) as f:
            f.write(body)
    else:
        p.unlink()
    if key == "picker":
        b.run("systemctl", "--user", "daemon-reload")
    elif key != "airplay" and shutil.which("kbuildsycoca6"):
        b.run("kbuildsycoca6")


def four_desktops():
    service, path, api = "org.kde.KWin", "/VirtualDesktopManager", "org.kde.KWin.VirtualDesktopManager"
    def prop(name):
        return int(b.run("qdbus6", service, path, api + "." + name))
    count = prop("count")
    for index in range(count, 4):
        if prop("count") != index:
            raise RuntimeError("Virtual desktops changed during setup. Check the layout in System Settings.")
        b.run("qdbus6", service, path, api + ".createDesktop", str(index), "Desktop " + str(index + 1))
    b.run("busctl", "--user", "set-property", service, path, api, "rows", "u", "1")
    if prop("rows") != 1 or prop("count") < 4:
        raise RuntimeError("KWin could not confirm the desktop layout.")


def themes(kind):
    check = "cursors" if kind == "cursor" else "index.theme"
    return sorted({p.name for root in ROOTS for p in (root / "icons").glob("*")
                   if (p / check).exists() and re.fullmatch(r"[A-Za-z0-9_.+-]+", p.name)
                   and (kind == "cursor" or not (p / "cursors").exists()) and p.name != "hicolor"},
                  key=lambda n: ("whitesur" not in n.lower(), n.lower()))


def select_theme(kind, name):
    if kind not in ("cursor", "icons") or name not in themes(kind):
        raise RuntimeError("Choose an installed theme.")
    if kind == "cursor":
        b.run("plasma-apply-cursortheme", name)
    else:
        b.write("icons", name)


def wallpaper(mode):
    if mode not in ("Day", "Night"):
        raise ValueError("Unknown wallpaper")
    b.run("plasma-apply-wallpaperimage", str(WALLPAPERS / ("Orbit-" + mode + ".jpg")))


def pin(app, targets):
    if not re.fullmatch(r"[a-zA-Z0-9._+-]+\.desktop", app) or not any(
            (root / "applications" / app).is_file() for root in ROOTS):
        raise ValueError("Choose an installed application launcher.")
    if not b.panel(dict(targets=targets, pin=app)).get("pinned"):
        raise RuntimeError("This dock has custom launchers. Use Pin to Task Manager from the app menu.")
