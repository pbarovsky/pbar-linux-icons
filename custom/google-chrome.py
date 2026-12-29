#!/usr/bin/env python3
"""Серая иконка Google Chrome (Icon=google-chrome) в стиле Neuwaita.

  apps/google-chrome-2.svg   серый диск со светлой «вертушкой», как прежняя
                             серая иконка (chrome-solid.svg)
  apps/google-chrome.svg     ссылка на выбранный вариант (CHOSEN)
  apps/com.google.Chrome.svg ссылка на google-chrome.svg

Запуск: ./custom/google-chrome.py  (нужен python3-skia-pathops)
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import pathops  # noqa: E402
from neuwaita import D, disc, gradient, move, op, parse_d, path, svg  # noqa: E402

HERE = Path(__file__).resolve().parent
NAME = "google-chrome"
ALIASES = ["com.google.Chrome"]
CHOSEN = 2  # номер выбранного варианта; None — основная иконка не создаётся


# «Вертушка» из chrome-solid.svg (viewBox 24, центр 11.983, 12.065, r 10)
BLADES_D = ("M19.176,8h-4.204C14.14,7.38,13.118,7,12,7c-1.41,0-2.679,0.589-3.588,1.528L6.045,6.806"
            "c-0.709-0.516-1.618,0.303-1.18,1.062l2.172,3.762C7.028,11.755,7,11.873,7,12"
            "c0,2.315,1.581,4.244,3.717,4.813l-0.32,3.024c-0.092,0.872,1.071,1.25,1.51,0.491"
            "l2.198-3.807C15.81,15.725,17,14.007,17,12c0-0.436-0.073-0.851-0.178-1.254"
            "l2.684-1.193C20.307,9.197,20.053,8,19.176,8z"
            "M10,12c0-1.105,0.895-2,2-2s2,0.895,2,2c0,1.105-0.895,2-2,2S10,13.105,10,12z")


def blades():
    p = parse_d(BLADES_D)
    p.fillType = pathops.FillType.EVEN_ODD
    p = pathops.simplify(p)
    s = 52.613155 / 10
    return p.transform(s, 0, 0, s, 64 - 11.983 * s, 60 - 12.065 * s)


def variant_2():
    """Серый диск со светлой «вертушкой», как прежняя серая иконка."""
    defs, base = disc(dict(face="url(#face)", rim_bottom="#bdbdbd", rim_top="#f2f2f2",
                           depth="#505050", depth_light="#666666"))
    defs += gradient("face", 30, 25, 100, 100, (0, "#ababab"), (1, "#6c6c6c"))
    defs += gradient("blades", 40, 30, 90, 90, (0, "#f2f2f2"), (1, "#c8c8c8"))
    b = blades()
    out = path(move(b, 0, 3), "#2b2b2b", ' fill-opacity="0.35"')
    out += path(b, "url(#blades)")
    out += path(op(b, move(b, 0, 1.6), D), "#ffffff")       # светлый верх
    out += path(op(b, move(b, 0, -1.8), D), "#a9a9a9")      # тень снизу
    return svg(128, defs, base + out)


VARIANTS = {2: variant_2}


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
