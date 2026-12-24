"""Запекание clip-path в геометрию SVG.

QtSvg (им рисует KDE) в сборке Ubuntu не поддерживает <clipPath>: элемент
пропускается, и обрезаемые фигуры рисуются целиком. Например, загнутый угол
иконок типов файлов Neuwaita — квадрат, который должен обрезаться по контуру
листа; в KDE он торчит закрашенным.

bake(svg_text) заменяет каждую обрезаемую фигуру на её пересечение с областью
обрезки (skia-pathops), а обводки превращает в заливку, чтобы их тоже можно
было обрезать. Градиенты с objectBoundingBox пересчитываются под исходные
границы фигуры, чтобы после обрезки не сдвинулись.

Если в файле встречается то, что тут не поддержано, бросается Unsupported —
тогда файл нужно оставить как есть.
"""
import copy
import math
import re
import xml.etree.ElementTree as ET

import pathops

SVG = "http://www.w3.org/2000/svg"
XLINK = "http://www.w3.org/1999/xlink"
for prefix, uri in {
    "": SVG, "xlink": XLINK,
    "inkscape": "http://www.inkscape.org/namespaces/inkscape",
    "sodipodi": "http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd",
    "rdf": "http://www.w3.org/1999/02/22-rdf-syntax-ns#",
    "cc": "http://creativecommons.org/ns#",
    "dc": "http://purl.org/dc/elements/1.1/",
}.items():
    ET.register_namespace(prefix, uri)

HREF = f"{{{XLINK}}}href"
SHAPES = {"path", "rect", "circle", "ellipse", "line", "polyline", "polygon"}
CONTAINERS = {"g", "a", "switch"}
GEOM_ATTRS = {"d", "x", "y", "width", "height", "rx", "ry", "cx", "cy", "r",
              "points", "x1", "y1", "x2", "y2", "pathLength"}
STROKE_PROPS = {"stroke", "stroke-width", "stroke-opacity", "stroke-linecap",
                "stroke-linejoin", "stroke-miterlimit", "stroke-dasharray",
                "stroke-dashoffset"}
FILL_PROPS = {"fill", "fill-opacity", "fill-rule"}
# Свойства, которые не наследуются
OWN_ONLY = {"clip-path", "opacity", "mask", "filter", "transform", "display"}
IDENTITY = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)


class Unsupported(Exception):
    pass


def tag(el) -> str:
    t = el.tag
    if not isinstance(t, str):
        return ""
    return t.split("}", 1)[1] if t.startswith(f"{{{SVG}}}") else ("" if "}" in t else t)


def num(v, default=0.0) -> float:
    if v is None or v == "":
        return default
    v = v.strip()
    if v.endswith("%"):
        raise Unsupported("percent length")
    return float(re.sub(r"(px)$", "", v))


# ------------------------------------------------------------- transforms
def mul(m, n):
    a, b, c, d, e, f = m
    A, B, C, D, E, F = n
    return (a * A + c * B, b * A + d * B, a * C + c * D, b * C + d * D,
            a * E + c * F + e, b * E + d * F + f)


def inverse(m):
    a, b, c, d, e, f = m
    det = a * d - b * c
    if abs(det) < 1e-12:
        raise Unsupported("singular transform")
    return (d / det, -b / det, -c / det, a / det,
            (c * f - d * e) / det, (b * e - a * f) / det)


def parse_transform(s):
    m = IDENTITY
    if not s:
        return m
    for name, args in re.findall(r"(\w+)\s*\(([^)]*)\)", s):
        v = [float(x) for x in re.findall(r"[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?", args)]
        if name == "matrix":
            t = tuple(v)
        elif name == "translate":
            t = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0)
        elif name == "scale":
            t = (v[0], 0, 0, v[1] if len(v) > 1 else v[0], 0, 0)
        elif name == "rotate":
            r = math.radians(v[0])
            t = (math.cos(r), math.sin(r), -math.sin(r), math.cos(r), 0, 0)
            if len(v) == 3:
                t = mul(mul((1, 0, 0, 1, v[1], v[2]), t), (1, 0, 0, 1, -v[1], -v[2]))
        elif name == "skewX":
            t = (1, 0, math.tan(math.radians(v[0])), 1, 0, 0)
        elif name == "skewY":
            t = (1, math.tan(math.radians(v[0])), 0, 1, 0, 0)
        else:
            raise Unsupported(f"transform {name}")
        m = mul(m, t)
    return m


def fmt_matrix(m):
    return "matrix(" + " ".join(f"{x:.6g}" for x in m) + ")"


def xform(path, m):
    return path if m == IDENTITY else path.transform(*m)


# ------------------------------------------------------------ path data
TOKEN = re.compile(r"[MmLlHhVvCcSsQqTtAaZz]|[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?")


def parse_d(d) -> pathops.Path:
    p = pathops.Path()
    toks = TOKEN.findall(d or "")
    i, cmd = 0, None
    cx = cy = sx = sy = 0.0
    last_ctrl = None  # (тип, x, y) для S/T
    open_sub = False

    def nums(k):
        nonlocal i
        out = [float(t) for t in toks[i:i + k]]
        if len(out) < k or any(t.isalpha() for t in toks[i:i + k]):
            raise Unsupported("bad path data")
        i += k
        return out

    def flag():
        # флаги дуги могут идти слитно: «a1 1 0 011 1»
        nonlocal i
        t = toks[i]
        if t[0] in "01" and len(t) > 1 and not t.startswith(("0.", "1.")):
            toks[i] = t[1:]
            return t[0] == "1"
        i += 1
        return float(t) != 0

    while i < len(toks):
        if toks[i].isalpha():
            cmd = toks[i]
            i += 1
            if cmd in "Zz":
                if open_sub:
                    p.close()
                cx, cy = sx, sy
                open_sub = False
                last_ctrl = None
                continue
        elif cmd is None:
            raise Unsupported("bad path data")
        rel = cmd.islower()
        c = cmd.upper()
        ox, oy = (cx, cy) if rel else (0.0, 0.0)
        ctrl = None
        if c == "M":
            x, y = nums(2)
            cx, cy = ox + x, oy + y
            p.moveTo(cx, cy)
            sx, sy = cx, cy
            open_sub = True
            cmd = "l" if rel else "L"
        elif c == "L":
            x, y = nums(2)
            cx, cy = ox + x, oy + y
            p.lineTo(cx, cy)
        elif c == "H":
            (x,) = nums(1)
            cx = ox + x
            p.lineTo(cx, cy)
        elif c == "V":
            (y,) = nums(1)
            cy = oy + y
            p.lineTo(cx, cy)
        elif c == "C":
            x1, y1, x2, y2, x, y = nums(6)
            p.cubicTo(ox + x1, oy + y1, ox + x2, oy + y2, ox + x, oy + y)
            ctrl = ("C", ox + x2, oy + y2)
            cx, cy = ox + x, oy + y
        elif c == "S":
            x2, y2, x, y = nums(4)
            x1, y1 = ((2 * cx - last_ctrl[1], 2 * cy - last_ctrl[2])
                      if last_ctrl and last_ctrl[0] == "C" else (cx, cy))
            p.cubicTo(x1, y1, ox + x2, oy + y2, ox + x, oy + y)
            ctrl = ("C", ox + x2, oy + y2)
            cx, cy = ox + x, oy + y
        elif c == "Q":
            x1, y1, x, y = nums(4)
            p.quadTo(ox + x1, oy + y1, ox + x, oy + y)
            ctrl = ("Q", ox + x1, oy + y1)
            cx, cy = ox + x, oy + y
        elif c == "T":
            x, y = nums(2)
            x1, y1 = ((2 * cx - last_ctrl[1], 2 * cy - last_ctrl[2])
                      if last_ctrl and last_ctrl[0] == "Q" else (cx, cy))
            p.quadTo(x1, y1, ox + x, oy + y)
            ctrl = ("Q", x1, y1)
            cx, cy = ox + x, oy + y
        elif c == "A":
            rx, ry, rot = nums(3)
            large, sweep = flag(), flag()
            x, y = nums(2)
            x, y = ox + x, oy + y
            if rx == 0 or ry == 0:
                p.lineTo(x, y)
            elif (x, y) != (cx, cy):
                p.arcTo(abs(rx), abs(ry), rot,
                        pathops.ArcSize.LARGE if large else pathops.ArcSize.SMALL,
                        pathops.Direction.CW if sweep else pathops.Direction.CCW, x, y)
            cx, cy = x, y
        else:
            raise Unsupported(f"path command {cmd}")
        last_ctrl = ctrl
    return p


def fmt_d(path) -> str:
    path = pathops.Path(path)  # копия
    path.convertConicsToQuads()
    n = lambda v: f"{round(v, 3):g}"  # noqa: E731
    out = []
    for verb, pts in path:
        if verb == pathops.PathVerb.MOVE:
            out.append("M" + " ".join(f"{n(x)} {n(y)}" for x, y in pts))
        elif verb == pathops.PathVerb.LINE:
            out.append("L" + " ".join(f"{n(x)} {n(y)}" for x, y in pts))
        elif verb == pathops.PathVerb.QUAD:
            out.append("Q" + " ".join(f"{n(x)} {n(y)}" for x, y in pts))
        elif verb == pathops.PathVerb.CUBIC:
            out.append("C" + " ".join(f"{n(x)} {n(y)}" for x, y in pts))
        elif verb == pathops.PathVerb.CLOSE:
            out.append("Z")
        else:
            raise Unsupported(f"verb {verb}")
    return "".join(out)


def ellipse(cx, cy, rx, ry) -> pathops.Path:
    p = pathops.Path()
    p.moveTo(cx + rx, cy)
    for x, y in ((cx, cy + ry), (cx - rx, cy), (cx, cy - ry), (cx + rx, cy)):
        p.arcTo(rx, ry, 0, pathops.ArcSize.SMALL, pathops.Direction.CW, x, y)
    p.close()
    return p


def shape_geometry(el) -> pathops.Path:
    """Геометрия фигуры в её собственных координатах (без transform).

    Дуги skia строит коническими сегментами, а булевы операции их не
    принимают, поэтому сразу переводим их в квадратичные кривые.
    """
    p = _shape_geometry(el)
    p.convertConicsToQuads()
    return p


def _shape_geometry(el) -> pathops.Path:
    t = tag(el)
    g = el.get
    if t == "path":
        return parse_d(g("d"))
    if t == "rect":
        x, y, w, h = num(g("x")), num(g("y")), num(g("width")), num(g("height"))
        rx, ry = g("rx"), g("ry")
        rx = num(rx) if rx not in (None, "auto") else None
        ry = num(ry) if ry not in (None, "auto") else None
        rx = ry if rx is None else rx
        ry = rx if ry is None else ry
        rx, ry = min(rx or 0, w / 2), min(ry or 0, h / 2)
        p = pathops.Path()
        if w <= 0 or h <= 0:
            return p
        if rx <= 0 or ry <= 0:
            p.moveTo(x, y)
            p.lineTo(x + w, y)
            p.lineTo(x + w, y + h)
            p.lineTo(x, y + h)
            p.close()
            return p
        cw, small = pathops.Direction.CW, pathops.ArcSize.SMALL
        p.moveTo(x + rx, y)
        p.lineTo(x + w - rx, y)
        p.arcTo(rx, ry, 0, small, cw, x + w, y + ry)
        p.lineTo(x + w, y + h - ry)
        p.arcTo(rx, ry, 0, small, cw, x + w - rx, y + h)
        p.lineTo(x + rx, y + h)
        p.arcTo(rx, ry, 0, small, cw, x, y + h - ry)
        p.lineTo(x, y + ry)
        p.arcTo(rx, ry, 0, small, cw, x + rx, y)
        p.close()
        return p
    if t == "circle":
        r = num(g("r"))
        return ellipse(num(g("cx")), num(g("cy")), r, r) if r > 0 else pathops.Path()
    if t == "ellipse":
        rx, ry = num(g("rx")), num(g("ry"))
        return ellipse(num(g("cx")), num(g("cy")), rx, ry) if rx > 0 and ry > 0 else pathops.Path()
    if t == "line":
        p = pathops.Path()
        p.moveTo(num(g("x1")), num(g("y1")))
        p.lineTo(num(g("x2")), num(g("y2")))
        return p
    if t in ("polyline", "polygon"):
        v = [float(x) for x in TOKEN.findall(g("points") or "") if not x.isalpha()]
        p = pathops.Path()
        for k in range(0, len(v) - 1, 2):
            (p.moveTo if k == 0 else p.lineTo)(v[k], v[k + 1])
        if t == "polygon" and v:
            p.close()
        return p
    raise Unsupported(f"shape {t}")


# ----------------------------------------------------------------- стили
def style_dict(el) -> dict:
    out = {}
    for part in (el.get("style") or "").split(";"):
        if ":" in part:
            k, v = part.split(":", 1)
            out[k.strip()] = v.strip()
    return out


def own_prop(el, name):
    st = style_dict(el)
    if name in st:
        return st[name]
    return el.get(name)


def set_prop(el, name, value):
    st = style_dict(el)
    if name in st:
        del st[name]
        el.set("style", ";".join(f"{k}:{v}" for k, v in st.items()))
        if not st:
            del el.attrib["style"]
    if value is None:
        el.attrib.pop(name, None)
    else:
        el.set(name, value)


class Doc:
    def __init__(self, root):
        self.root = root
        self.parent = {c: p for p in root.iter() for c in p}
        self.ids = {el.get("id"): el for el in root.iter() if el.get("id")}
        self.counter = 0
        defs = next((el for el in root if tag(el) == "defs"), None)
        if defs is None:
            defs = ET.Element(f"{{{SVG}}}defs")
            root.insert(0, defs)
        self.defs = defs

    def prop(self, el, name, default=None):
        """Вычисленное значение свойства с учётом наследования."""
        while el is not None:
            v = own_prop(el, name)
            if v is not None and v != "inherit":
                return v
            if name in OWN_ONLY:
                return default
            el = self.parent.get(el)
        return default

    def ref(self, value):
        m = re.match(r"\s*url\(\s*['\"]?#([^'\")]+)['\"]?\s*\)", value or "")
        if not m:
            return None
        el = self.ids.get(m.group(1))
        if el is None:
            raise Unsupported(f"missing #{m.group(1)}")
        return el

    def new_id(self, base):
        while True:
            self.counter += 1
            i = f"{base}-cb{self.counter}"
            if i not in self.ids:
                return i

    # --- clipPath -> геометрия в координатах ссылающегося элемента
    def clip_geometry(self, cp, bbox):
        if tag(cp) != "clipPath":
            raise Unsupported("clip-path is not clipPath")
        if own_prop(cp, "clip-path") not in (None, "none"):
            raise Unsupported("nested clip-path")
        result = None
        for child in cp:
            t = tag(child)
            if not t or t in ("title", "desc"):
                continue
            if own_prop(child, "display") == "none":
                continue
            if own_prop(child, "clip-path") not in (None, "none"):
                raise Unsupported("clip-path inside clipPath")
            m = parse_transform(child.get("transform"))
            target = child
            if t == "use":
                target = self.ids.get((child.get(HREF) or child.get("href") or "").lstrip("#"))
                if target is None or tag(target) not in SHAPES:
                    raise Unsupported("clipPath use target")
                m = mul(mul(m, (1, 0, 0, 1, num(child.get("x")), num(child.get("y")))),
                        parse_transform(target.get("transform")))
            elif t not in SHAPES:
                continue  # по спецификации <g> и прочее внутри clipPath не учитываются
            geom = shape_geometry(target)
            rule = own_prop(target, "clip-rule") or own_prop(child, "clip-rule") \
                or own_prop(cp, "clip-rule") or "nonzero"
            geom.fillType = pathops.FillType.EVEN_ODD if rule == "evenodd" else pathops.FillType.WINDING
            geom = xform(geom, m)
            result = geom if result is None else pathops.op(result, geom, pathops.PathOp.UNION)
        if result is None:
            result = pathops.Path()
        result = xform(result, parse_transform(cp.get("transform")))
        if cp.get("clipPathUnits") == "objectBoundingBox":
            if bbox is None:
                raise Unsupported("objectBoundingBox clip on group")
            x0, y0, x1, y1 = bbox
            result = xform(result, (x1 - x0, 0, 0, y1 - y0, x0, y0))
        return result

    # --- градиент с objectBoundingBox -> userSpaceOnUse по исходным границам
    def fix_paint(self, paint, bbox):
        try:
            el = self.ref(paint)
        except Unsupported:
            return paint  # ссылка в никуда: как было, так и останется
        if el is None:
            return paint
        t = tag(el)
        if t == "pattern":
            raise Unsupported("pattern paint")
        if t not in ("linearGradient", "radialGradient"):
            raise Unsupported(f"paint server {t}")
        chain, cur = [], el
        while cur is not None and len(chain) < 10:
            chain.append(cur)
            href = (cur.get(HREF) or cur.get("href") or "").lstrip("#")
            cur = self.ids.get(href) if href else None
        units = next((g.get("gradientUnits") for g in chain if g.get("gradientUnits")), "objectBoundingBox")
        if units == "userSpaceOnUse":
            return paint
        x0, y0, x1, y1 = bbox
        if x1 - x0 <= 0 or y1 - y0 <= 0:
            return paint
        new = ET.Element(el.tag)
        for g in reversed(chain):  # ближайший к элементу важнее
            for k, v in g.attrib.items():
                if k not in ("id", HREF, "href"):
                    new.set(k, v)
        stops = next((g for g in chain if any(tag(s) == "stop" for s in g)), None)
        if stops is not None:
            for s in stops:
                new.append(copy.deepcopy(s))
        m = mul((x1 - x0, 0, 0, y1 - y0, x0, y0), parse_transform(new.get("gradientTransform")))
        new.set("gradientUnits", "userSpaceOnUse")
        new.set("gradientTransform", fmt_matrix(m))
        nid = self.new_id(el.get("id") or "grad")
        new.set("id", nid)
        self.defs.append(new)
        self.ids[nid] = new
        return f"url(#{nid})"


# ---------------------------------------------------------------- запекание
def paint_of(doc, el, name, default):
    v = doc.prop(el, name, default)
    if v == "currentColor":
        v = doc.prop(el, "color", "black")
    m = re.match(r"\s*(url\([^)]*\))", v or "")
    return m.group(1) if m else v


def bake_shape(doc, el, clip):
    """Заменяет фигуру el на <g> с обрезанными заливкой и обводкой."""
    if doc.prop(el, "vector-effect") == "non-scaling-stroke":
        raise Unsupported("non-scaling-stroke")
    if any(doc.prop(el, m) not in (None, "none") for m in ("marker", "marker-start", "marker-mid", "marker-end")):
        raise Unsupported("markers")
    geom = shape_geometry(el)
    rule = doc.prop(el, "fill-rule", "nonzero")
    geom.fillType = pathops.FillType.EVEN_ODD if rule == "evenodd" else pathops.FillType.WINDING
    bbox = geom.bounds
    fill = paint_of(doc, el, "fill", "black")
    stroke = paint_of(doc, el, "stroke", "none")
    width = num(doc.prop(el, "stroke-width", "1"), 1.0)

    parts = []
    if fill not in ("none", "transparent") and tag(el) != "line":
        f = pathops.op(geom, clip, pathops.PathOp.INTERSECTION)
        if len(list(f)):
            parts.append((f, doc.fix_paint(fill, bbox), doc.prop(el, "fill-opacity", "1")))
    if stroke not in ("none", "transparent") and width > 0:
        cap = {"round": pathops.LineCap.ROUND_CAP, "square": pathops.LineCap.SQUARE_CAP}.get(
            doc.prop(el, "stroke-linecap", "butt"), pathops.LineCap.BUTT_CAP)
        join = {"round": pathops.LineJoin.ROUND_JOIN, "bevel": pathops.LineJoin.BEVEL_JOIN}.get(
            doc.prop(el, "stroke-linejoin", "miter"), pathops.LineJoin.MITER_JOIN)
        dash = doc.prop(el, "stroke-dasharray", "none")
        dash = None if dash in ("none", "") else [num(x) for x in re.split(r"[\s,]+", dash.strip())]
        if dash and len(dash) % 2:
            dash = dash * 2
        s = pathops.Path(geom)
        s.fillType = pathops.FillType.WINDING
        s.stroke(width, cap, join, num(doc.prop(el, "stroke-miterlimit", "4"), 4.0),
                 dash, num(doc.prop(el, "stroke-dashoffset", "0")))
        s.convertConicsToQuads()
        s = pathops.op(s, clip, pathops.PathOp.INTERSECTION)
        if len(list(s)):
            parts.append((s, doc.fix_paint(stroke, bbox), doc.prop(el, "stroke-opacity", "1")))

    g = ET.Element(f"{{{SVG}}}g")
    for k in ("id", "transform", "opacity", "mask", "filter", "class", "display", "visibility"):
        v = own_prop(el, k)
        if v is not None:
            g.set(k, v)
    for geom_part, paint, opacity in parts:
        p = ET.SubElement(g, f"{{{SVG}}}path")
        p.set("d", fmt_d(geom_part))
        p.set("fill", paint)
        p.set("stroke", "none")
        if geom_part.fillType in (pathops.FillType.EVEN_ODD, pathops.FillType.INVERSE_EVEN_ODD):
            p.set("fill-rule", "evenodd")
        else:
            p.set("fill-rule", "nonzero")
        p.set("fill-opacity", opacity)
    return g


def expand_use(doc, el):
    target = doc.ids.get((el.get(HREF) or el.get("href") or "").lstrip("#"))
    if target is None:
        raise Unsupported("use target")
    if tag(target) in ("symbol", "svg"):
        raise Unsupported("use of symbol/svg")
    g = ET.Element(f"{{{SVG}}}g")
    m = mul(parse_transform(el.get("transform")), (1, 0, 0, 1, num(el.get("x")), num(el.get("y"))))
    if m != IDENTITY:
        g.set("transform", fmt_matrix(m))
    for k, v in el.attrib.items():
        if k not in ("x", "y", "width", "height", "transform", HREF, "href"):
            g.set(k, v)
    clone = copy.deepcopy(target)
    for e in clone.iter():
        e.attrib.pop("id", None)
    g.append(clone)
    return g


def use_target_clipped(doc, el):
    target = doc.ids.get((el.get(HREF) or el.get("href") or "").lstrip("#"))
    return target is not None and any(
        own_prop(e, "clip-path") not in (None, "none") for e in target.iter())


def walk(doc, el, clip):
    """clip — область обрезки в координатах родителя el (или None)."""
    t = tag(el)
    if not t or t in ("defs", "clipPath", "mask", "pattern", "symbol", "marker",
                      "linearGradient", "radialGradient", "metadata", "title", "desc", "style"):
        return el
    own = own_prop(el, "clip-path")
    if own not in (None, "none"):
        try:
            doc.ref(own)
        except Unsupported:
            # ссылка на несуществующий clipPath: браузеры и rsvg её игнорируют
            set_prop(el, "clip-path", None)
            own = None
    target_clipped = t == "use" and use_target_clipped(doc, el)
    if clip is None and (own in (None, "none")) and not target_clipped and not any(
            own_prop(e, "clip-path") not in (None, "none") for e in el.iter()):
        return el
    m = parse_transform(el.get("transform"))
    local = xform(clip, inverse(m)) if clip is not None else None

    if t == "use" and (local is not None or own not in (None, "none") or target_clipped):
        if own not in (None, "none") and (num(el.get("x")) or num(el.get("y"))):
            raise Unsupported("clip-path on use with x/y")
        g = expand_use(doc, el)
        replace(doc, el, g)
        return walk(doc, g, clip)

    if own not in (None, "none"):
        cp = doc.ref(own)
        if cp is None:
            raise Unsupported("bad clip-path")
        bbox = None
        if t in SHAPES:
            bbox = shape_geometry(el).bounds
        cg = doc.clip_geometry(cp, bbox)
        local = cg if local is None else pathops.op(local, cg, pathops.PathOp.INTERSECTION)
        set_prop(el, "clip-path", None)

    if t in SHAPES:
        if local is None:
            return el
        g = bake_shape(doc, el, local)
        replace(doc, el, g)
        return g
    if t in CONTAINERS or t == "svg":
        if t == "svg" and el is not doc.root:
            raise Unsupported("nested svg")
        for child in list(el):
            walk(doc, child, local)
        return el
    if local is not None:
        raise Unsupported(f"cannot clip {t}")
    return el


def replace(doc, old, new):
    parent = doc.parent[old]
    idx = list(parent).index(old)
    parent.remove(old)
    parent.insert(idx, new)
    doc.parent[new] = parent
    for p in new.iter():
        for c in p:
            doc.parent[c] = p


def bake(svg_text: str) -> str:
    """Возвращает SVG без clip-path. Бросает Unsupported, если не может."""
    try:
        root = ET.fromstring(svg_text)
    except ET.ParseError as e:
        raise Unsupported(f"xml: {e}") from e
    doc = Doc(root)
    try:
        walk(doc, root, None)
    except (pathops.PathOpsError, pathops.UnsupportedVerbError,
            pathops.OpenPathError, ValueError, IndexError, KeyError) as e:
        raise Unsupported(f"{type(e).__name__}: {e}") from e
    hidden = {"defs", "clipPath", "mask", "pattern", "symbol", "marker"}

    def check(el):
        if tag(el) in hidden:
            return
        if own_prop(el, "clip-path") not in (None, "none"):
            raise Unsupported(f"clip-path left on <{tag(el)}>")
        for c in el:
            check(c)
    check(root)
    # в неотрисовываемых частях (defs и т. п.) clip-path просто убираем
    for e in root.iter():
        if own_prop(e, "clip-path") not in (None, "none"):
            set_prop(e, "clip-path", None)
    # <clipPath> больше никто не использует
    for p in list(root.iter()):
        for c in list(p):
            if tag(c) == "clipPath":
                p.remove(c)
    return ET.tostring(root, encoding="unicode")
