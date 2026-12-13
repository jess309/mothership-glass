# SPDX-License-Identifier: GPL-3.0-only
"""Snow Leopard inspired shelf, drawn as native, stretchable KSvg panel slices."""
from xml.etree import ElementTree as ET

NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", NS)
ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")


def shelf(svg, opacity, light, *, solid=False):
    """Build the shelf and its panel shadow. Leave layout and applets to Plasma."""
    if svg is None:  # The settings illustration only needs the three middle slices.
        svg = f'<svg xmlns="{NS}" width="64" height="64"><defs/><g id="south-center"/></svg>'
    root = ET.fromstring(svg)
    nodes = {el.get("id"): el for el in root.iter() if el.get("id")}
    defs = root.find("{*}defs")
    if defs is None or (not solid and "south-center" not in nodes):
        raise RuntimeError("The selected theme needs Mothership's bottom panel artwork.")

    def element(parent, tag, **attrs):
        return ET.SubElement(parent, f"{{{NS}}}{tag}", {k: str(v) for k, v in attrs.items()})

    def part(name):
        node = nodes.get(name)
        if node is None:
            node = element(root, "g", id=name)
        else:
            node.clear()
            node.tag = f"{{{NS}}}g"
            node.set("id", name)
        return node

    def rect(group, w, h, fill="none", x=0, y=0):
        return element(group, "rect", x=x, y=y, width=w, height=h, fill=fill)

    def ramp(name, stops):
        g = element(defs, "linearGradient", id=name, gradientUnits="userSpaceOnUse",
                    x1=0, x2=0, y1=0, y2=64)
        for y, color, alpha in stops:
            element(g, "stop", offset=y/64, **{"stop-color":color, "stop-opacity":alpha})
        return f"url(#{name})"

    if solid:
        # The opaque fallback has flat, tiled centers. Tile repetition would
        # split the shelf's height-dependent gradient at fractional scales.
        if "hint-tile-center" in nodes:
            nodes["hint-tile-center"].attrib.pop("id")
        for edge in ("top", "bottom", "left", "right"):
            w, h = (8, 4) if edge in ("left", "right") else (4, 8)
            rect(part(f"south-hint-{edge}-margin"), w, h, "#ff40a0")

    # The back rail, polished glass plane and front bevel share one continuous
    # profile across the middle and both end caps. All alpha is composited by Qt.
    tint = "#eff8ff" if light else "#536989"
    plane = ramp("snow-plane", [
        (28,"#efffff",.91), (29,"#d3f4ff",.57), (30,"#a3c8ed",.21),
        (36,"#deeeff",.26), (44,"#ddeeff",.14), (47,"#a7cff5",.05),
        (54,"#1c365c",.17), (58,"#8fc3f2",.22), (59.4,"#e3fbff",.65),
        (60,"#ffffff",.95), (60.8,"#c9eaff",.68), (61.5,"#7ca1c9",.34),
        (62.8,"#0d2241",.56), (63.6,"#b3d9fb",.64), (64,"#edfaff",.86)])
    rail = ramp("snow-rail", [
        (28,"#ffffff",.9), (40,"#b2dfff",.45), (51,"#effdff",.73),
        (60,"#ffffff",.94), (62,"#809ec4",.48), (64,"#d7efff",.84)])

    # 1 + 64 + 1 at the normal height. The middle row stretches vertically
    # and contains the entire shelf, including when Plasma omits a border.
    for prefix in ("south-", "mask-south-"):
        rect(part(prefix+"hint-stretch-borders"), 2, 2, "#399bee")
        for side in ("", "left", "right"):
            width = 32 if side else 64
            top = part(prefix+"top"+side)
            rect(top, width, 1)
            rect(part(prefix+"bottom"+side), width, 1)
            center = part(prefix+(side or "center"))
            rect(center, width, 64)
            if side == "right":
                center = element(center, "g", transform="translate(32 0) scale(-1 1)")
            if prefix == "mask-south-":
                # Plasma uses the blur bounds for mouse input too. A single
                # small anchor preserves the upper half of every icon's hit area.
                if not side:
                    element(top, "path", d="M0 0 h0.08 v1 h-0.08 Z", fill="#000")
                if side:
                    element(center, "path", d="M32 29.5 H26.6 L2.5 60.5 Q1.4 63 4 63 H32 Z", fill="#000")
                else:
                    rect(center, 64, 33.5, "#000", y=29.5)
                continue

            shape = ("M32 28 H27 Q24.8 28 23.5 29.8 L1.4 57.8 Q0 59.4 0 61 "
                     "Q0 64 3.5 64 H32 Z") if side else "M0 28 H64 V64 H0 Z"
            element(center, "path", d=shape, fill=tint, **{"fill-opacity":round(opacity, 3)})
            element(center, "path", d=shape, fill=plane)
            if side:
                element(center, "path", fill=rail,
                        d="M27 28 Q24.8 28 23.5 29.8 L1.4 57.8 Q0 59.4 0 61 Q0 64 3.5 64 "
                          "Q1.2 63.4 1.6 61 Q1.8 59.5 3.1 58 L24.8 30.5 Q26 29 28 29 Z")
    # Plasma's window shadow uses the unprefixed shadow-* tiles even when
    # the panel itself uses south-*. A rectangular shadow outlines the empty
    # space above the shelf. Keep every painted pixel below the front lip.
    base = element(defs, "linearGradient", id="snow-under", x1=0, x2=0, y1=0, y2=1)
    end = element(defs, "radialGradient", id="snow-end", cx=1, cy=0, r=1, fx=1, fy=0)
    for gradient in (base, end):
        for offset, alpha in ((0, .29), (.2, .19), (.5, .075), (.8, .015), (1, 0)):
            element(gradient, "stop", offset=offset, **{"stop-color":"#000510", "stop-opacity":alpha})
    for prefix in ("shadow-", "south-shadow-"):
        for edge in ("top", "left", "right", "topleft", "topright", "bottom", "bottomleft", "bottomright"):
            tile = part(prefix + edge)
            rect(tile, 24, 24)  # Preserve the bounds even for fully transparent tiles.
            if edge.startswith("bottom"):
                if edge == "bottomright":
                    tile = element(tile, "g", transform="translate(24 0) scale(-1 1)")
                fill = "url(#snow-under)" if edge == "bottom" else "url(#snow-end)"
                rect(tile, 24, 12, fill, y=12)
    rect(part("mothership-shelf"), 1, 1, "#000")
    return ET.tostring(root, encoding="unicode")


def lights(svg, *, liquid=False):
    """Keep progress and group icons. Use dots on glass and illuminated lamps on the shelf."""
    extra = ['''<defs>
    <radialGradient id="snow-aura">
      <stop offset="0" stop-color="#eaffff"/>
      <stop offset=".36" stop-color="#50dcff" stop-opacity=".82"/>
      <stop offset="1" stop-color="#0091ff" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="snow-hover" cx=".5" cy=".48" r=".5">
      <stop offset="0" stop-color="#e0f7ff" stop-opacity=".25"/>
      <stop offset=".68" stop-color="#8bdaff" stop-opacity=".14"/>
      <stop offset="1" stop-color="#56baff" stop-opacity="0"/>
    </radialGradient></defs>''']
    for state in ("normal", "focus", "minimized", "hover", "attention"):
        for hover in (False, True):
            if hover and state == "hover":
                continue
            prefix = "south-" + state + ("-hover" if hover else "")
            lamp = ""
            if state != "hover":
                alpha = {"focus":1, "minimized":.58}.get(state,.86)
                core = "#ffbf46" if state == "attention" else "#eeffff"
                if liquid:
                    # Keep a small white keyline visible over dark wallpaper.
                    # Focus is wider, so it also reads without a color cue.
                    x = 27 if state == "focus" else 29.5
                    ink = {"focus": "#135ed1", "attention": "#b94712"}.get(state, "#253b58")
                    lamp = (f'<rect x="{x}" y="2.5" width="{64-2*x}" height="5" rx="2.5" '
                            f'fill="{ink}" opacity="{alpha}" stroke="#ffffff" stroke-opacity=".76"/>')
                else:
                    lamp = (f'<g opacity="{alpha}"><ellipse cx="32" cy="5" rx="11" ry="5" fill="url(#snow-aura)"/>'
                            f'<ellipse cx="32" cy="5" rx="3.3" ry="1.8" fill="{core}"/></g>')
            fill = "url(#snow-hover)" if hover or state in ("hover","attention") else "none"
            extra.append(f'''<rect id="{prefix}-center" width="64" height="42" fill="{fill}"/>
                <rect id="{prefix}-top" width="64" height="12" fill="none"/>
                <g id="{prefix}-bottom"><rect width="64" height="12" fill="none"/>{lamp}</g>
                <rect id="{prefix}-hint-top-margin" width="4" height="2"/>
                <rect id="{prefix}-hint-bottom-margin" width="2" height="4"/>
                <rect id="{prefix}-hint-left-margin" width="4" height="2"/>
                <rect id="{prefix}-hint-right-margin" width="2" height="4"/>''')
    result = svg.replace("</svg>", "".join(extra) + "</svg>")
    ET.fromstring(result)
    return result
