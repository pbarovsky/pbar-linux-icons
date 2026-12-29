#!/usr/bin/env python3
"""Иконки Битрикс24 в стиле Neuwaita (см. GUIDELINES.md в репозитории Neuwaita).

Пишет:
  apps/bitrix24-web.svg    плитка: синяя, облако с «24»
  apps/bitrix24.svg        ссылка на bitrix24-web.svg
  apps/bitrix24-chat.svg   плитка: зелёная, реплика с «24»
  status/bitrix24-<статус>.svg   трей 32×32: белое облако с прорезанными «24»
                                 и цветной значок статуса

Только сплошные пути и градиенты: без filter, mask и clipPath, которые
QtSvg (KDE) не рисует. Тень логотипа — жёсткая копия более тёмным цветом,
как у Telegram в Neuwaita.

Запуск: ./custom/bitrix24.py  (нужен python3-skia-pathops)
"""
import sys
from pathlib import Path

import pathops

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent))
from clipbake import ellipse, fmt_d, parse_d  # noqa: E402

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


def stroke(d, width):
    p = parse_d(d)
    p.stroke(width, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
    p.convertConicsToQuads()
    return pathops.simplify(p)


# Облако в единичных координатах: ширина 70 (x −35…35), y −29…20, низ плоский
CLOUD = union(
    circle(-22, 7, 13),           # левый бугор
    circle(-2, -8, 21),           # центральный
    circle(20, 5, 15),            # правый
    rrect(-22, 5, 42, 15, 0.01),  # плоское основание
)

# Реплика (чат): скруглённый прямоугольник с хвостиком слева внизу
BUBBLE = union(
    rrect(-34, -26, 68, 46, 21),
    parse_d("M-27 8 Q-27 24 -36 31 Q-18 31 -6 18 Z"),
)

# «24»: обводка скруглённым пером, центр в (0, 0)
DIGITS_D = ("M-20.25 -6 A7 7 0 0 1 -6.25 -6 C-6.25 1 -20.25 6 -20.25 13 H-6.25"
            "M14.75 13 V-13 L-0.25 7 H20.25")


def digits(width=7.5):
    return stroke(DIGITS_D, width)


def logo(shape, dx, dy, s, digits_at=(0, 5), digits_scale=0.8):
    """Фигура и цифры, перенесённые в координаты иконки."""
    body = move(shape, dx, dy, s)
    num = move(digits(), digits_at[0], digits_at[1], digits_scale)
    num = move(num, dx, dy, s)
    return body, num


# ------------------------------------------------------------------- вывод
def path(d, fill, extra=""):
    return f'  <path fill="{fill}"{extra} d="{fmt_d(d)}"/>\n'


def shaded_logo(body, num, c):
    """Логотип с тональной объёмностью (как самолётик Telegram) и тенью."""
    out = path(move(body, 0, 3.5), c["shadow"], c.get("shadow_extra", ""))
    out += path(body, c["logo"])
    out += path(op(body, move(body, 0, 2.2), D), c["logo_light"])   # светлый верх
    out += path(op(body, move(body, 0, -2.5), D), c["logo_dark"])   # тень снизу
    out += path(num, c["digits"])
    return out


def svg(size, defs, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
            f'viewBox="0 0 {size} {size}">\n <defs>\n{defs} </defs>\n{body}</svg>\n')


def stops(*pairs):
    return "".join(f'   <stop offset="{o}" stop-color="{c}"/>\n' for o, c in pairs)


def tile_icon(c, body, num):
    defs = (
        '  <linearGradient id="depth" x1="11.5" y1="0" x2="116.5" y2="0" gradientUnits="userSpaceOnUse">\n'
        + stops((0, c["depth"]), (0.05, c["depth_light"]), (0.1, c["depth"]),
                (0.9, c["depth"]), (0.95, c["depth_light"]), (1, c["depth"]))
        + '  </linearGradient>\n'
        '  <linearGradient id="rim" x1="64" y1="112.5" x2="64" y2="7.5" gradientUnits="userSpaceOnUse">\n'
        + stops((0, c["rim_bottom"]), (1, c["rim_top"]))
        + '  </linearGradient>\n'
        '  <linearGradient id="face" x1="64" y1="9.6" x2="64" y2="110.4" gradientUnits="userSpaceOnUse">\n'
        + stops((0, c["face_top"]), (1, c["face_bottom"]))
        + '  </linearGradient>\n')
    out = ('  <rect id="rect440" x="11.5" y="15.5" width="105" height="105" rx="13" ry="13" fill="url(#depth)"/>\n'
           '  <rect id="rect358" x="11.5" y="7.5" width="105" height="105" rx="13" ry="13" fill="url(#rim)"/>\n'
           '  <rect id="rect338" x="13.622333" y="9.6223326" width="100.75533" height="100.75533" '
           'rx="12" ry="12" fill="url(#face)"/>\n')
    return svg(128, defs, out + shaded_logo(body, num, c))


# ------------------------------------------------------------------ цвета
# Рецепт из GUIDELINES: лицевая сторона — фирменный цвет, ободок — светлее
# вплоть до почти белого сверху, «толщина» — темнее и насыщеннее.
WEB = dict(  # плитка от бирюзового к синему, как оригинальный bitrix24-web
    face_top="#21c4e4", face_bottom="#0a6ff2", rim_bottom="#4f95f6", rim_top="#d6f4fb",
    depth="#0646c2", depth_light="#0a5ce0",
    shadow="#032f7a", shadow_extra=' fill-opacity="0.35"',
    logo="#e8f5ff", logo_light="#ffffff", logo_dark="#b9d9f7", digits="#0677c5",
)
CHAT = dict(  # зелёная плитка, как оригинальный bitrix24-chat
    face_top="#8be43c", face_bottom="#1fcf4d", rim_bottom="#6fe47c", rim_top="#e6fbd9",
    depth="#0d9433", depth_light="#14b142",
    shadow="#05601f", shadow_extra=' fill-opacity="0.3"',
    logo="#effcf3", logo_light="#ffffff", logo_dark="#c1eccf", digits="#048688",
)

# ---------------------------------------------------------------- трей
# Значок статуса: круг r 7.875 справа вверху (как у ProtonVPN), белый символ
BADGE_CX, BADGE_CY, BADGE_R = 21.875, 9.875, 7.875
STATUSES = {
    #          цвет       символ (белая обводка 2, скруглённые концы)
    "online": ("#2ec27e", "M18.5 10 L21 12.5 L25.5 7.5"),             # ✓
    "away":   ("#e5a50a", "M21.875 5.9 V9.875 L24.6 11.5"),           # часы
    "break":  ("#ff7800", "M19.9 6.9 V12.85 M23.85 6.9 V12.85"),      # пауза
    "dnd":    ("#ed333b", "M18 9.875 H25.75"),                         # —
    "offline": None,                                                  # полупрозрачное, без значка
}


BADGE_GAP = 1.5      # прозрачный зазор между облаком и значком
OFFLINE_OPACITY = 0.5


def tray_icon(status):
    """Чисто белое облако, «24» прорезаны насквозь, без теней.

    Цветной только значок статуса; вокруг него в облаке прозрачный зазор,
    чтобы значок не сливался с белым.
    """
    body, num = logo(CLOUD, 14, 21, 0.39, digits_at=(0, 2), digits_scale=0.76)
    cloud = op(body, num, D)
    extra = ""
    if STATUSES[status]:
        cloud = op(cloud, circle(BADGE_CX, BADGE_CY, BADGE_R + BADGE_GAP), D)
    else:
        extra = f' fill-opacity="{OFFLINE_OPACITY}"'
    out = path(cloud, "#ffffff", extra)
    if STATUSES[status]:
        color, glyph = STATUSES[status]
        out += (f'  <circle cx="{BADGE_CX}" cy="{BADGE_CY}" r="{BADGE_R}" fill="{color}"/>\n'
                f'  <path d="{glyph}" fill="none" stroke="#ffffff" stroke-width="2" '
                'stroke-linecap="round" stroke-linejoin="round"/>\n')
    return svg(32, "", out)


def main():
    (HERE / "apps").mkdir(exist_ok=True)
    (HERE / "status").mkdir(exist_ok=True)
    # Логотип ≈ 70% лицевой стороны, центр ≈ (64, 60)
    body, num = logo(CLOUD, 64, 64.5, 1.05)
    (HERE / "apps/bitrix24-web.svg").write_text(tile_icon(WEB, body, num))
    main_icon = HERE / "apps/bitrix24.svg"
    main_icon.unlink(missing_ok=True)
    main_icon.symlink_to("bitrix24-web.svg")
    body, num = logo(BUBBLE, 64, 62.5, 1.0, digits_at=(0, -3), digits_scale=0.82)
    (HERE / "apps/bitrix24-chat.svg").write_text(tile_icon(CHAT, body, num))
    for st in STATUSES:
        (HERE / f"status/bitrix24-{st}.svg").write_text(tray_icon(st))
    print("Готово:", HERE)


if __name__ == "__main__":
    main()
