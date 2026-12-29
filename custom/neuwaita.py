"""Общие заготовки для своих иконок в стиле Neuwaita.

Геометрия и слои — по GUIDELINES.md из репозитория Neuwaita. Всё рисуется
сплошными путями и градиентами: без filter, mask и clipPath, которые QtSvg
(KDE) не рисует.
"""
import math
import sys
from pathlib import Path

import pathops

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from clipbake import ellipse, fmt_d, parse_d  # noqa: E402,F401

U, I, D = pathops.PathOp.UNION, pathops.PathOp.INTERSECTION, pathops.PathOp.DIFFERENCE


# ------------------------------------------------------------------ геометрия
def op(a, b, how):
    for p in (a, b):
        p.convertConicsToQuads()
    return pathops.op(a, b, how)


def union(*paths):
    out = paths[0]
    for p in paths[1:]:
        out = op(out, p, U)
    return out


def rrect(x, y, w, h, r):
    p = pathops.Path()
    cw, small = pathops.Direction.CW, pathops.ArcSize.SMALL
    p.moveTo(x + r, y)
    p.lineTo(x + w - r, y)
    p.arcTo(r, r, 0, small, cw, x + w, y + r)
    p.lineTo(x + w, y + h - r)
    p.arcTo(r, r, 0, small, cw, x + w - r, y + h)
    p.lineTo(x + r, y + h)
    p.arcTo(r, r, 0, small, cw, x, y + h - r)
    p.lineTo(x, y + r)
    p.arcTo(r, r, 0, small, cw, x + r, y)
    p.close()
    p.convertConicsToQuads()
    return p


def circle(cx, cy, r):
    p = ellipse(cx, cy, r, r)
    p.convertConicsToQuads()
    return p


def move(p, dx=0.0, dy=0.0, s=1.0):
    return p.transform(s, 0, 0, s, dx, dy)


def skew_x(p, degrees):
    """Наклон по x: при отрицательном угле верх уходит вправо."""
    return p.transform(1, 0, math.tan(math.radians(degrees)), 1, 0, 0)


def rotate(p, degrees, cx=0.0, cy=0.0):
    """Поворот по часовой стрелке (ось y направлена вниз) вокруг (cx, cy)."""
    a = math.radians(degrees)
    c, s = math.cos(a), math.sin(a)
    return p.transform(c, s, -s, c, cx - c * cx + s * cy, cy - s * cx - c * cy)


def stroke(d, width):
    p = parse_d(d)
    p.stroke(width, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
    p.convertConicsToQuads()
    return pathops.simplify(p)


# ------------------------------------------------------------------- вывод
def path(d, fill, extra=""):
    return f'  <path fill="{fill}"{extra} d="{fmt_d(d)}"/>\n'


def svg(size, defs, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
            f'viewBox="0 0 {size} {size}">\n <defs>\n{defs} </defs>\n{body}</svg>\n')


def stops(*pairs):
    return "".join(f'   <stop offset="{o}" stop-color="{c}"/>\n' for o, c in pairs)


def gradient(gid, x1, y1, x2, y2, *pairs):
    return (f'  <linearGradient id="{gid}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
            'gradientUnits="userSpaceOnUse">\n' + stops(*pairs) + '  </linearGradient>\n')


def tile(c):
    """Стандартная плитка Neuwaita: «толщина», ободок, лицевая сторона.

    Возвращает (defs, слои). Ключи c: face_top, face_bottom, rim_bottom,
    rim_top, depth, depth_light.
    """
    defs = (gradient("depth", 11.5, 0, 116.5, 0,
                     (0, c["depth"]), (0.05, c["depth_light"]), (0.1, c["depth"]),
                     (0.9, c["depth"]), (0.95, c["depth_light"]), (1, c["depth"]))
            + gradient("rim", 64, 112.5, 64, 7.5, (0, c["rim_bottom"]), (1, c["rim_top"]))
            + gradient("face", 64, 9.6, 64, 110.4, (0, c["face_top"]), (1, c["face_bottom"])))
    body = ('  <rect id="rect440" x="11.5" y="15.5" width="105" height="105" rx="13" ry="13" fill="url(#depth)"/>\n'
            '  <rect id="rect358" x="11.5" y="7.5" width="105" height="105" rx="13" ry="13" fill="url(#rim)"/>\n'
            '  <rect id="rect338" x="13.622333" y="9.6223326" width="100.75533" height="100.75533" '
            'rx="12" ry="12" fill="url(#face)"/>\n')
    return defs, body


def disc(c):
    """Стандартный диск Neuwaita: «толщина»-капсула, ободок, лицевая сторона.

    Возвращает (defs, слои). Ключи c: face, rim_bottom, rim_top, depth,
    depth_light. face может быть и ссылкой на градиент (url(#…)).
    """
    defs = (gradient("discDepth", 9, 0, 119, 0,
                     (0, c["depth"]), (0.3, c["depth"]), (0.5, c["depth_light"]),
                     (0.7, c["depth"]), (1, c["depth"]))
            + gradient("discRim", 64, 115, 64, 5, (0, c["rim_bottom"]), (1, c["rim_top"])))
    body = ('  <path id="circle1035" fill="url(#discDepth)" d="M 64 5 A 55 55 0 0 0 9 60 L 9 68 '
            'A 55 55 0 0 0 64 123 A 55 55 0 0 0 119 68 L 119 60 A 55 55 0 0 0 64 5 z"/>\n'
            '  <circle id="path953" cx="64" cy="60" r="55" fill="url(#discRim)"/>\n'
            f'  <circle id="circle417" cx="64" cy="60" r="52.613155" fill="{c["face"]}"/>\n')
    return defs, body


# Нейтральные плитки из GUIDELINES
LIGHT_TILE = dict(face_top="#e6e6e6", face_bottom="#e6e6e6", rim_bottom="#f1f1f1", rim_top="#ffffff",
                  depth="#999999", depth_light="#b3b3b3")
DARK_TILE = dict(face_top="#0c0c0c", face_bottom="#2b2b2b", rim_bottom="#888888", rim_top="#e6e6e6",
                 depth="#636363", depth_light="#727272")
