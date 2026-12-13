# SPDX-License-Identifier: GPL-3.0-only
"""Generate user-owned variants without modifying the installed themes."""
import gzip
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
from xml.etree import ElementTree as ET
from shelf import lights, shelf

HOME = Path.home()
DATA = Path(os.getenv("XDG_DATA_HOME") or HOME / ".local/share")
CONFIG = Path(os.getenv("XDG_CONFIG_HOME") or HOME / ".config")
STATE = Path(os.getenv("XDG_STATE_HOME") or HOME / ".local/state") / "mothership-glass/settings"
ROOTS = [DATA, *(Path(x) for x in (os.getenv("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":") if x.startswith("/"))]
PLASMA = Path("plasma/desktoptheme")
AURORAE = Path("aurorae/themes")
DECORATION = "MothershipGlass-dark"
SVG_PREFIX = "__aurorae__svg__"
NIGHT_DECORATION = "MothershipGlassNight"
DARK_DECORATIONS = {SVG_PREFIX + name for name in (DECORATION, NIGHT_DECORATION + "A", NIGHT_DECORATION + "B")}
STAMP = ".mothership-settings.json"


def locate(relative):
    return next((p / relative for p in ROOTS if (p / relative).exists()), None)


def manifest(folder):
    try:
        data = json.loads((folder / STAMP).read_text())
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def kv_source(light):
    name = "KvMojaveLight" if light else "MothershipGlassDark"
    for base in [CONFIG, *ROOTS]:
        for theme in (name, name.removesuffix("Dark")):
            path = base / "Kvantum" / theme / name
            if all(path.with_suffix(ext).is_file() for ext in (".svg", ".kvconfig")):
                return path
    return None


def publish(folder, settings, render):
    folder.parent.mkdir(parents=True, exist_ok=True)
    if folder.is_symlink() or (folder.exists() and not manifest(folder)):
        raise RuntimeError(f"An unmanaged theme already exists at {folder}")
    with tempfile.TemporaryDirectory(dir=folder.parent, prefix=".build-") as space:
        target = Path(space) / "new"
        target.mkdir()
        render(target)
        (target / STAMP).write_text(json.dumps(settings, sort_keys=True))
        previous = Path(space) / "old"
        if folder.exists():
            folder.rename(previous)
        try:
            target.rename(folder)
        except OSError:
            if previous.exists():
                previous.rename(folder)
            raise


def build_kvantum(options, current):
    light = options["light"]
    source = kv_source(light)
    if not source:
        raise RuntimeError("Kvantum theme files are missing. Install Kvantum and Mothership Glass.")
    name = ("MothershipDay" if light else "MothershipNight") + ("B" if current.endswith("A") else "A")
    values = {"reduce_window_opacity": options["windows"], "reduce_menu_opacity": options["menus"]}
    def render(target):
        text = source.with_suffix(".kvconfig").read_text()
        for key, number in values.items():
            text, count = re.subn("^" + key + r"=.*$", f"{key}={number}", text, flags=re.M)
            if not count:
                raise RuntimeError("Unsupported Kvantum theme. Missing " + key)
        (target / (name + ".kvconfig")).write_text(text)
        shutil.copyfile(source.with_suffix(".svg"), target / (name + ".svg"))
    publish(CONFIG / "Kvantum" / name, values, render)
    return name


def match_titlebar(svg, toolbar, transparency):
    """Sample the top of the toolbar over the window using Qt's own alpha rounding."""
    from PyQt6.QtCore import QRectF
    from PyQt6.QtGui import QImage, QPainter
    from PyQt6.QtSvg import QSvgRenderer

    style = QSvgRenderer(str(toolbar))
    if not style.isValid():
        raise RuntimeError("Could not load the Mothership toolbar.")
    for state, suffix in [("active", ""), ("inactive", "-inactive")]:
        sample = QImage(2, 256, QImage.Format.Format_ARGB32_Premultiplied)
        sample.fill(0)
        painter = QPainter(sample)
        painter.setOpacity(1 - transparency / 100)
        style.render(painter, "window-normal" + suffix, QRectF(sample.rect()))
        painter.setOpacity(1)
        style.render(painter, "toolbar-normal" + suffix, QRectF(sample.rect()))
        painter.end()
        edge = sample.pixelColor(1, 0)
        svg, n = re.subn(
            rf'(<stop id="mothership-edge-{state}" [^>]*?)stop-color="[^"]+" stop-opacity="[^"]+"',
            rf'\g<1>stop-color="{edge.name()}" stop-opacity="{edge.alphaF():.5f}"', svg)
        if n != 1 or not edge.alpha():
            raise RuntimeError("Unsupported Mothership title bar.")
    return svg


def build_decoration(current, kv, transparency):
    """Keep the installed decoration immutable and retain the previous one for Undo."""
    source = locate(AURORAE / DECORATION)
    toolbar = CONFIG / "Kvantum" / kv / (kv + ".svg")
    if not source or not (source / "decoration.svg").is_file():
        return current
    svg = (source / "decoration.svg").read_text()
    if 'id="mothership-edge-active"' not in svg or 'id="mothership-toolbar-active"' not in toolbar.read_text():
        return current  # Separately installed artwork from an older release.
    name = NIGHT_DECORATION + ("B" if current.endswith("A") else "A")

    def render(target):
        for asset in source.glob("*.svg"):
            if asset.name != "decoration.svg":
                shutil.copyfile(asset, target / asset.name)
        shutil.copyfile(source / (DECORATION + "rc"), target / (name + "rc"))
        meta = json.loads((source / "metadata.json").read_text())
        meta["KPlugin"].update(Id=name, Name="Mothership Glass · Night " + name[-1])
        (target / "metadata.json").write_text(json.dumps(meta, indent=2))
        (target / "decoration.svg").write_text(match_titlebar(svg, toolbar, transparency))
    publish(DATA / AURORAE / name, {"windows": transparency}, render)
    return SVG_PREFIX + name


def artwork(source):
    file = source.with_suffix(".svg")
    raw = file.read_bytes() if file.exists() else gzip.decompress(source.with_suffix(".svgz").read_bytes())
    return raw.decode()


def frame(source, opacity, light, dock_opacity=None):
    # Change only the painted base. Preserve the blur mask, shadows and rim gradients.
    svg = artwork(source)
    colors = ["#243449", "#1b2639", "#354863", "#263950", "#152235"]
    matched = 0
    for color in colors:
        alpha = dock_opacity if color == "#354863" and dock_opacity is not None else opacity
        new = "#edf4ff" if light else color
        svg, n = re.subn(f'fill="{color}" fill-opacity="[0-9.]+"',
                         f'fill="{new}" fill-opacity="{alpha:.2f}"', svg)
        matched += n
    if not matched:
        raise RuntimeError("Unsupported Mothership frame " + str(source.name))
    ET.fromstring(svg)
    return svg


def build_plasma(options, current):
    light = options["light"]
    base = locate(PLASMA / "MothershipGlass")
    if not base:
        raise RuntimeError("Install the Mothership Glass Plasma style first.")
    name = "MothershipGlass" + ("Day" if light else "Night") + ("Clear" if options["clear"] else "Tinted")
    name += "B" if current.endswith("A") else "A"
    def render(target):
        # Light controls inherit Breeze's light SVGs. Dark controls retain the original assets.
        if not light:
            shutil.copytree(base, target, dirs_exist_ok=True, ignore=shutil.ignore_patterns("metadata.desktop"))
        else:
            shutil.copyfile(locate(PLASMA / "breeze-light/colors") or locate("color-schemes/BreezeLight.colors"), target / "colors")
            shutil.copyfile(base / "plasmarc", target / "plasmarc")
        meta = json.loads((base / "metadata.json").read_text())
        meta["KPlugin"].update(Id=name, Name="Mothership Glass · " + ("Light" if light else "Dark") + " " + name[-1],
                               Description="Personal appearance settings")
        (target / "metadata.json").write_text(json.dumps(meta, indent=2))
        for path, key in [("widgets/panel-background", "panels"), ("dialogs/background", "popups")]:
            out = target / path
            out.parent.mkdir(exist_ok=True)
            out.with_suffix(".svgz").unlink(missing_ok=True)
            dock_opacity = 1 - options["dockGlass"] / 100
            svg = frame(base / path, 1 - options[key] / 100, light, dock_opacity)
            if key == "panels" and options["dockStyle"] == "snow":
                svg = shelf(svg, dock_opacity, light)
                # Keep the shelf silhouette if an adaptive panel becomes opaque.
                solid = Path("solid/widgets/panel-background")
                fallback = (locate(PLASMA/"default"/solid.parent) if light else base/solid.parent)
                if fallback and any((fallback/solid.name).with_suffix(ext).exists() for ext in (".svg", ".svgz")):
                    solid_out = target / solid
                    solid_out.parent.mkdir(parents=True, exist_ok=True)
                    solid_out.with_suffix(".svgz").unlink(missing_ok=True)
                    solid_out.with_suffix(".svg").write_text(shelf(artwork(fallback/solid.name), 1, light, solid=True))
                tasks = base / "widgets/tasks"
                if any(tasks.with_suffix(ext).exists() for ext in (".svg", ".svgz")):
                    (target/"widgets/tasks.svgz").unlink(missing_ok=True)
                    (target/"widgets/tasks.svg").write_text(lights(artwork(tasks)))
            out.with_suffix(".svg").write_text(svg)
    publish(DATA / PLASMA / name, {k: options[k] for k in ("light","clear","panels","dockGlass","dockStyle","popups")}, render)
    return name
