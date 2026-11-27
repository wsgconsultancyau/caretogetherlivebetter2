"""Turn a raw SVG string (from config/icons.py) into Dash SVG components, unchanged."""
import re
import xml.etree.ElementTree as ET

import dash_svg

_TAGS = {"svg": "Svg", "path": "Path", "rect": "Rect", "circle": "Circle",
         "ellipse": "Ellipse", "line": "Line", "polyline": "Polyline", "g": "G"}


def _camel(name):
    return re.sub(r"-([a-z])", lambda m: m.group(1).upper(), name)


def _convert(el):
    tag = el.tag.split("}")[-1]
    cls = getattr(dash_svg, _TAGS[tag])
    allowed = set(cls()._prop_names)
    props, style = {}, {}
    for k, v in el.attrib.items():
        if k.startswith("aria-"):
            props[k] = v
            continue
        ck = _camel(k)
        if ck in allowed:
            props[ck] = v
        else:  # e.g. stroke-width on <svg>: same effect as an inherited CSS property
            style[ck] = v
    if style:
        props["style"] = style
    kids = [_convert(c) for c in el]
    if kids:
        props["children"] = kids
    return cls(**props)


def svg(raw):
    return _convert(ET.fromstring(raw))
