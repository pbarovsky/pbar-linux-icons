#!/usr/bin/env python3
"""Иконка браузера Helium (Icon=helium) в стиле Neuwaita.

Синяя плитка (#152673 → #5567ba, как оригинал) с радиальным свечением
за рисунком. Рисунок — восьмилучевая звезда из Papirus (net.imput.helium):
простая белая фигура без каймы, с лёгкой тенью.

  apps/helium-1.svg   синяя плитка со звездой из Papirus
  apps/helium.svg     ссылка на выбранный вариант (CHOSEN)

Свечение — радиальный градиент (его QtSvg рисует), без filter.

Запуск: ./custom/helium.py  (нужен python3-skia-pathops)
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import pathops  # noqa: E402
from neuwaita import move, parse_d, path, svg, tile  # noqa: E402

HERE = Path(__file__).resolve().parent
NAME = "helium"
ALIASES = []
CHOSEN = 1  # номер выбранного варианта; None — основная иконка не создаётся

CX, CY = 64, 60


# Звезда Helium из Papirus (64×64, центр 31.5, 32.5, плитка 55)
PAPIRUS_STAR = (
    "m31.5 10a1.5 1.5 0 0 0-1.5 1.5v16.378906l-14.439453-14.439453a1.5 1.5 0 0 0-2.121094 0 "
    "1.5 1.5 0 0 0 0 2.121094l14.439453 14.439453h-16.378906a1.5 1.5 0 0 0-1.5 1.5 1.5 1.5 0 0 0 "
    "1.5 1.5h16.378906l-14.439453 14.439453a1.5 1.5 0 0 0 0 2.121094 1.5 1.5 0 0 0 2.121094 0"
    "l14.439453-14.439453v16.378906a1.5 1.5 0 0 0 1.5 1.5 1.5 1.5 0 0 0 1.5-1.5v-16.378906"
    "l14.439453 14.439453a1.5 1.5 0 0 0 2.121094 0 1.5 1.5 0 0 0 0-2.121094l-14.439453-14.439453"
    "h16.378906a1.5 1.5 0 0 0 1.5-1.5 1.5 1.5 0 0 0-1.5-1.5h-16.378906l14.439453-14.439453"
    "a1.5 1.5 0 0 0 0-2.121094 1.5 1.5 0 0 0-1.060547-0.439453 1.5 1.5 0 0 0-1.060547 0.439453"
    "l-14.439453 14.439453v-16.378906a1.5 1.5 0 0 0-1.5-1.5z")
# Плитка Papirus 55 → лицевая сторона Neuwaita 100.76; чуть меньше, чтобы было видно свечение
STAR_SCALE = 100.75533 / 55 * 0.92


def star():
    s = STAR_SCALE
    p = parse_d(PAPIRUS_STAR)
    p.convertConicsToQuads()
    p = pathops.simplify(p)
    return p.transform(s, 0, 0, s, CX - 31.5 * s, CY - 32.5 * s)


def glow(gid, color, opacity, r):
    return (f'  <radialGradient id="{gid}" cx="{CX}" cy="{CY}" r="{r}" gradientUnits="userSpaceOnUse">\n'
            f'   <stop offset="0" stop-color="{color}" stop-opacity="{opacity}"/>\n'
            f'   <stop offset="1" stop-color="{color}" stop-opacity="0"/>\n'
            '  </radialGradient>\n')


BLUE_TILE = dict(face_top="#152673", face_bottom="#5567ba", rim_bottom="#7a89cf", rim_top="#dfe4fb",
                 depth="#0d1a55", depth_light="#1a2b78")


def variant_1():
    defs, base = tile(BLUE_TILE)
    defs += glow("halo", "#b4c0ff", 0.55, 46)
    halo = ('  <rect x="13.622333" y="9.6223326" width="100.75533" height="100.75533" '
            'rx="12" ry="12" fill="url(#halo)"/>\n')
    st = star()
    out = path(move(st, 0, 2.5), "#0b1446", ' fill-opacity="0.35"')  # тень, как в Papirus
    out += path(st, "#ffffff")
    return svg(128, defs, base + halo + out)


VARIANTS = {1: variant_1}


def main():
    apps = HERE / "apps"
    apps.mkdir(exist_ok=True)
    for n, make in VARIANTS.items():
        (apps / f"{NAME}-{n}.svg").write_text(make())
    for name in [NAME, *ALIASES]:
        (apps / f"{name}.svg").unlink(missing_ok=True)
    if CHOSEN:
        (apps / f"{NAME}.svg").symlink_to(f"{NAME}-{CHOSEN}.svg")
        for a in ALIASES:
            (apps / f"{a}.svg").symlink_to(f"{NAME}.svg")
    print("Готово:", apps)


if __name__ == "__main__":
    main()
