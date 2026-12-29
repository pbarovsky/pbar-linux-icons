#!/usr/bin/env python3
"""Иконка RSCode (com.rokartur.rscode, Icon=rscode) в стиле Neuwaita.

Логотип RSCode: наклонённая тёмная «капсула» с двумя белыми глазами
на оранжевой («ржавой») плитке. Варианты на выбор:

  apps/rscode-1.svg   оранжевая плитка, тёмная капсула, белые глаза (как оригинал)
  apps/rscode-2.svg   тёмная плитка (как Zed), оранжевая капсула, тёмные глаза
  apps/rscode-3.svg   светлая плитка (как VS Code, VSCodium), оранжевая капсула
  apps/rscode-4.svg   свободная форма: сама капсула с «толщиной» и ободком

Основная иконка apps/rscode.svg — ссылка на выбранный вариант (CHOSEN).
Пока вариант не выбран, она не создаётся.

Запуск: ./custom/rscode.py  (нужен python3-skia-pathops)
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from neuwaita import (D, DARK_TILE, LIGHT_TILE, gradient, move, op, path,  # noqa: E402
                      rrect, skew_x, svg, tile, union)

HERE = Path(__file__).resolve().parent
CHOSEN = 1  # номер выбранного варианта (1–4); None — rscode.svg не создаётся

SKEW = -8  # наклон капсулы, как в оригинале: верх смещён вправо


# ------------------------------------------------------------------ геометрия
def capsule(w=37.5, h=66, r=11):
    """Капсула с центром в (0, 0)."""
    return skew_x(rrect(-w / 2, -h / 2, w, h, r), SKEW)


def eyes(s=1.0, size=1.0):
    """Два глаза в верхней трети капсулы (в её координатах, масштаб s).

    size — дополнительный масштаб самих глаз (центры остаются на месте).
    """
    w, h, r = 7.5 * s * size, 6.6 * s * size, 1.8 * s * size
    y = -12 * s
    left = rrect(-3.7 * s - w / 2, y - h / 2, w, h, r)
    right = rrect(8.3 * s - w / 2, y - h / 2, w, h, r)
    return skew_x(union(left, right), SKEW)


def at(p, x, y):
    return move(p, x, y)


# ------------------------------------------------------------------- логотип
TILE_SCALE = 1.06  # капсула ≈ 70% лицевой стороны плитки
EYES_SCALE = 1.1   # глаза чуть крупнее оригинала, чтобы читались в 32 px


def logo_on_tile(c, cx=64, cy=60):
    """Капсула с глазами на плитке: жёсткая тень, градиент, светлый верх."""
    k = TILE_SCALE
    body = at(capsule(37.5 * k, 66 * k, 11 * k), cx, cy)
    eye = at(eyes(k, EYES_SCALE), cx, cy)
    x0, y0, x1, y1 = body.bounds
    defs = gradient("body", 0, y0, 0, y1, (0, c["body_top"]), (1, c["body_bottom"]))
    out = path(move(body, 0, 3.5), c["shadow"], c.get("shadow_extra", ""))
    out += path(body, "url(#body)")
    out += path(op(body, move(body, 0, 1.8), D), c["body_light"])        # светлый верх
    if c.get("body_dark"):
        out += path(op(body, move(body, 0, -2.2), D), c["body_dark"])    # тень снизу
    out += path(eye, c["eyes"])
    return defs, out


def tile_icon(base, c):
    tdefs, tbody = tile(base)
    ldefs, lbody = logo_on_tile(c)
    return svg(128, tdefs + ldefs, tbody + lbody)


def freeform_icon():
    """Капсула-персонаж без подложки: «толщина» 8 px, ободок, лицевая сторона."""
    k = 1.6
    w, h, r = 37.5 * k, 66 * k, 11 * k
    cx, cy = 64, 56              # верх ≈ 3, низ с «толщиной» ≈ 117
    rim = at(capsule(w, h, r), cx, cy)
    face = at(capsule(w - 4.2, h - 4.2, r - 2.1), cx, cy)
    depth = move(rim, 0, 8)
    x0, y0, x1, y1 = union(rim, depth).bounds
    defs = (gradient("depth", x0, 0, x1, 0,
                     (0, "#2e170d"), (0.05, "#4f2817"), (0.1, "#2e170d"),
                     (0.9, "#2e170d"), (0.95, "#4f2817"), (1, "#2e170d"))
            + gradient("rim", 0, y1 - 8, 0, y0, (0, "#7a3d23"), (1, "#f2b99a"))
            + gradient("face", 0, y0 + 2, 0, y1 - 10, (0, "#161210"), (1, "#5a2d1b")))
    out = path(depth, "url(#depth)")
    out += path(rim, "url(#rim)")
    out += path(face, "url(#face)")
    out += path(at(eyes(k, EYES_SCALE), cx, cy), "#ffffff")
    return svg(128, defs, out)


# ------------------------------------------------------------------ цвета
# Оранжевая плитка: фирменный «ржавый» цвет RSCode (#fe7948 → #ec6736)
ORANGE_TILE = dict(face_top="#fe7948", face_bottom="#ec6736", rim_bottom="#fb9a6e", rim_top="#ffe3d4",
                   depth="#b8401a", depth_light="#d4562b")
DARK_BODY = dict(body_top="#141211", body_bottom="#5a2d1b", body_light="#3d312b",
                 eyes="#ffffff", shadow="#c4511f")
ORANGE_BODY = dict(body_top="#ff8a55", body_bottom="#e8602e", body_light="#ffc3a3", body_dark="#c4511f")

VARIANTS = {
    1: lambda: tile_icon(ORANGE_TILE, DARK_BODY),
    2: lambda: tile_icon(DARK_TILE, dict(ORANGE_BODY, eyes="#1a1412",
                                         shadow="#000000", shadow_extra=' fill-opacity="0.35"')),
    3: lambda: tile_icon(LIGHT_TILE, dict(ORANGE_BODY, eyes="#ffffff",
                                          shadow="#000000", shadow_extra=' fill-opacity="0.18"')),
    4: freeform_icon,
}


def main():
    apps = HERE / "apps"
    apps.mkdir(exist_ok=True)
    for n, make in VARIANTS.items():
        (apps / f"rscode-{n}.svg").write_text(make())
    main_icon = apps / "rscode.svg"
    main_icon.unlink(missing_ok=True)
    if CHOSEN:
        main_icon.symlink_to(f"rscode-{CHOSEN}.svg")
    print("Готово:", apps)


if __name__ == "__main__":
    main()
