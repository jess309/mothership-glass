# SPDX-License-Identifier: GPL-3.0-only
"""Generate user-owned variants without modifying the installed themes."""
from contextlib import ExitStack, contextmanager
from contextvars import ContextVar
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
DAY_DECORATION = "MothershipGlassDay"
DARK_DECORATIONS = {SVG_PREFIX + name for name in (DECORATION, NIGHT_DECORATION + "A", NIGHT_DECORATION + "B")}
DAY_DECORATIONS = {SVG_PREFIX + DAY_DECORATION + slot for slot in ("A", "B")}
STAMP = ".mothership-settings.json"
_staging = ContextVar("theme_staging", default=None)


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


@contextmanager
def staged_themes():
    """Retain any replaced A/B slots until the entire settings Apply succeeds."""
    with ExitStack() as stack:
        token = _staging.set(stack)
        try:
            yield
        finally:
            _staging.reset(token)


def publish(folder, settings, render):
    folder.parent.mkdir(parents=True, exist_ok=True)
    if folder.is_symlink() or (folder.exists() and not manifest(folder)):
        raise RuntimeError(f"An unmanaged theme already exists at {folder}")
    with ExitStack() as local:
        stack = _staging.get() or local
        space = stack.enter_context(tempfile.TemporaryDirectory(dir=folder.parent, prefix=".build-"))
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

        def restore_replaced(error, *_):
            # Undo still names the inactive slot if a later operation fails.
            if error is not None and previous.exists():
                folder.rename(target)
                previous.rename(folder)
        stack.push(restore_replaced)


def day_glass(transparency):
    """The last Aurorae stop and first client stop share straight RGBA."""
    alpha = f"{1 - transparency / 400:.4f}"
    return (("active", "#fcfeff", "#edf3fa", alpha),
            ("inactive", "#f7f9fc", "#edf1f6", alpha))


def light_windows(svg, config, transparency):
    """Continue the title into Kvantum without repainting the join under menus."""
    # Use a single backdrop even when an app has both a menu and a toolbar.
    # KvMojaveLight reuses its original menubar graphics for embedded title
    # bars, so leave the artwork itself and all button states alone.
    for element, replacement, expected in (("window", "mothership-window", 1),
                                            ("dialog", "mothership-window", 1),
                                            ("menubar", "none", 4)):
        config, n = re.subn(rf"^((?:frame|interior)\.element=){element}$",
                            rf"\g<1>{replacement}", config, flags=re.M)
        if n != expected:
            raise RuntimeError("Unsupported Kvantum Light theme. Missing " + element + " elements.")

    root = ET.fromstring(svg)
    defs = ET.SubElement(root, "defs")
    for state, _, edge, alpha in day_glass(transparency):
        suffix = "" if state == "active" else "-inactive"
        body = "#f6f8fc" if state == "active" else "#f2f5f9"
        name = "mothership-window-normal" + suffix
        # Keep the header legible, then reach the chosen transparency below it.
        gradient = ET.SubElement(defs, "linearGradient", id=name + "-fade", x1="0", y1="0", x2="0", y2="1")
        for offset, color, opacity in (("0.01", edge, alpha),
                                       ("0.11", body, f"{1 - transparency / 450:.4f}"),
                                       ("0.31", body, f"{1 - transparency / 100:.4f}")):
            ET.SubElement(gradient, "stop", {"offset": offset, "stop-color": color, "stop-opacity": opacity})
        ET.SubElement(root, "rect", id=name, width="32", height="32", fill=f"url(#{name}-fade)")
    return ET.tostring(root, encoding="unicode"), config


def build_kvantum(options, current):
    light = options["light"]
    source = kv_source(light)
    if not source:
        raise RuntimeError("Kvantum theme files are missing. Install Kvantum and Mothership Glass.")
    name = ("MothershipDay" if light else "MothershipNight") + ("B" if current.endswith("A") else "A")
    values = {"reduce_window_opacity": options["windows"], "reduce_menu_opacity": options["menus"]}
    def render(target):
        text = source.with_suffix(".kvconfig").read_text()
        art = source.with_suffix(".svg")
        if light:
            svg, text = light_windows(art.read_text(), text, options["windows"])
            (target / (name + ".svg")).write_text(svg)
        else:
            shutil.copyfile(art, target / (name + ".svg"))
        for key, number in values.items():
            if light and key == "reduce_window_opacity":
                number = 0  # Applied once in the gradient. Keep the slider in the manifest.
            text, count = re.subn("^" + key + r"=.*$", f"{key}={number}", text, flags=re.M)
            if not count:
                raise RuntimeError("Unsupported Kvantum theme. Missing " + key)
        (target / (name + ".kvconfig")).write_text(text)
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


def light_titlebar(svg, transparency):
    """Tint the shared Aurorae gradients. Files reads the resulting center tiles."""
    root = ET.fromstring(svg)
    for state, top, edge, alpha in day_glass(transparency):
        gradient = root.find(f".//*[@id='mothership-title-{state}']")
        if gradient is None or len(gradient) != 2 or gradient[1].get("id") != f"mothership-edge-{state}":
            return None  # An older decoration without the shared edge artwork.
        gradient[0].attrib.update({"stop-color": top, "stop-opacity": f"{1 - transparency / 1000:.4f}"})
        gradient[1].attrib.update({"stop-color": edge, "stop-opacity": alpha})
    # Continue the glass at the bottom corners. A silver rim keeps the same
    # outline against dark wallpaper, including partially covered pixels.
    for path in root.findall(".//{*}path"):
        fill = path.get("fill")
        if fill in ("#151e2d", "#1a1a1a"):
            state = "active" if fill == "#151e2d" else "inactive"
            path.set("fill", f"url(#mothership-join-{state})")
            path.attrib.pop("fill-opacity", None)
            path.attrib.pop("opacity", None)
        elif fill == "#000000" and path.get("opacity") == "0.36":
            path.attrib.update(fill="#cfddee", opacity="0.56")
    return ET.tostring(root, encoding="unicode")


def build_decoration(current, kv, transparency, light=False):
    """Keep the installed decoration immutable and retain the previous one for Undo."""
    source = locate(AURORAE / DECORATION)
    assets = ("decoration.svg", DECORATION + "rc", "metadata.json")
    if not source or not all((source / file).is_file() for file in assets):
        return current
    svg = (source / "decoration.svg").read_text()
    rc = (source / (DECORATION + "rc")).read_text()
    if light:
        svg = light_titlebar(svg, transparency)
        if not svg:
            return current
        for key, value in (("ActiveTextColor", "0,0,0"), ("InactiveTextColor", "0,0,0"),
                           ("UseTextShadow", "false")):
            rc, count = re.subn(rf"^{key}=.*$", f"{key}={value}", rc, flags=re.M)
            if count != 1:
                return current
    else:
        toolbar = CONFIG / "Kvantum" / kv / (kv + ".svg")
        if ('id="mothership-edge-active"' not in svg or not toolbar.is_file()
                or 'id="mothership-toolbar-active"' not in toolbar.read_text()):
            return current  # Separately installed artwork from an older release.
        svg = match_titlebar(svg, toolbar, transparency)
    name = (DAY_DECORATION if light else NIGHT_DECORATION) + ("B" if current.endswith("A") else "A")

    def render(target):
        for asset in source.glob("*.svg"):
            if asset.name != "decoration.svg":
                shutil.copyfile(asset, target / asset.name)
        (target / (name + "rc")).write_text(rc)
        meta = json.loads((source / "metadata.json").read_text())
        mode = "Day" if light else "Night"
        meta["KPlugin"].update(Id=name, Name=f"Mothership Glass · {mode} {name[-1]}")
        (target / "metadata.json").write_text(json.dumps(meta, indent=2))
        (target / "decoration.svg").write_text(svg)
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
            if key == "panels":
                # Keep the same rounded corners or shelf silhouette when
                # Plasma switches an adaptive panel to its opaque artwork.
                snow = options["dockStyle"] == "snow"
                solid = Path("solid/widgets/panel-background")
                fallback = None
                if light:
                    fallback = frame(base / path, 1, True, 1)
                elif snow and any((base / solid).with_suffix(ext).exists() for ext in (".svg", ".svgz")):
                    fallback = artwork(base / solid)
                if snow:
                    svg = shelf(svg, dock_opacity, light)
                    if fallback:
                        fallback = shelf(fallback, 1, light, solid=True)
                if fallback:
                    solid_out = target / solid
                    solid_out.parent.mkdir(parents=True, exist_ok=True)
                    solid_out.with_suffix(".svgz").unlink(missing_ok=True)
                    solid_out.with_suffix(".svg").write_text(fallback)
            out.with_suffix(".svg").write_text(svg)
        # Breeze's default task background colors a whole tile per app. Keep
        # the translucent dock continuous and mark running apps at the base.
        if light or options["dockStyle"] == "snow":
            tasks = base / "widgets/tasks"
            if any(tasks.with_suffix(ext).exists() for ext in (".svg", ".svgz")):
                (target/"widgets/tasks.svgz").unlink(missing_ok=True)
                (target/"widgets/tasks.svg").write_text(lights(artwork(tasks), liquid=options["dockStyle"] == "glass"))
    publish(DATA / PLASMA / name, {k: options[k] for k in ("light","clear","panels","dockGlass","dockStyle","popups")}, render)
    return name
