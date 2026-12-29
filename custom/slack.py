#!/usr/bin/env python3
"""Иконка Slack (com.slack.Slack, slack) в стиле Neuwaita.

Знак Slack: четыре пары «палочка + кнопка» в фирменных цветах. У каждого
элемента своя жёсткая тень более тёмным оттенком его цвета.

  apps/slack-1.svg            белый диск (как Slack в Neuwaita)
  apps/slack.svg              ссылка на выбранный вариант (CHOSEN)
  apps/com.slack.Slack.svg    ссылка на slack.svg

Запуск: ./custom/slack.py  (нужен python3-skia-pathops)
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import pathops  # noqa: E402
from neuwaita import D, disc, move, op, parse_d, path, svg  # noqa: E402

HERE = Path(__file__).resolve().parent
NAME = "slack"
ALIASES = ["com.slack.Slack"]
CHOSEN = 1  # номер выбранного варианта; None — основная иконка не создаётся

# Знак Slack в координатах 0…122.8: (цвет, тень, пути)
MARK = [
    ("#e01e5a", "#a3123f", [
        "M25.8 77.6c0 7.1-5.8 12.9-12.9 12.9S0 84.7 0 77.6s5.8-12.9 12.9-12.9h12.9v12.9z",
        "M32.3 77.6c0-7.1 5.8-12.9 12.9-12.9s12.9 5.8 12.9 12.9v32.3c0 7.1-5.8 12.9-12.9 12.9"
        "s-12.9-5.8-12.9-12.9V77.6z"]),
    ("#36c5f0", "#1d8db6", [
        "M45.2 25.8c-7.1 0-12.9-5.8-12.9-12.9S38.1 0 45.2 0s12.9 5.8 12.9 12.9v12.9H45.2z",
        "M45.2 32.3c7.1 0 12.9 5.8 12.9 12.9s-5.8 12.9-12.9 12.9H12.9C5.8 58.1 0 52.3 0 45.2"
        "s5.8-12.9 12.9-12.9h32.3z"]),
    ("#2eb67d", "#1a7f55", [
        "M97 45.2c0-7.1 5.8-12.9 12.9-12.9s12.9 5.8 12.9 12.9-5.8 12.9-12.9 12.9H97V45.2z",
        "M90.5 45.2c0 7.1-5.8 12.9-12.9 12.9s-12.9-5.8-12.9-12.9V12.9C64.7 5.8 70.5 0 77.6 0"
        "s12.9 5.8 12.9 12.9v32.3z"]),
    ("#ecb22e", "#ae7f10", [
        "M77.6 97c7.1 0 12.9 5.8 12.9 12.9s-5.8 12.9-12.9 12.9-12.9-5.8-12.9-12.9V97h12.9z",
        "M77.6 90.5c-7.1 0-12.9-5.8-12.9-12.9s5.8-12.9 12.9-12.9h32.3c7.1 0 12.9 5.8 12.9 12.9"
        "s-5.8 12.9-12.9 12.9H77.6z"]),
]


def mark_layers(size=62, cx=64, cy=60, light="#ffffff"):
    """Знак размером size с центром (cx, cy): тени, затем элементы."""
    s = size / 122.8
    t = (s, 0, 0, s, cx - 61.4 * s, cy - 61.4 * s)
    shadows, faces = "", ""
    for color, dark, ds in MARK:
        for d in ds:
            p = pathops.simplify(parse_d(d).transform(*t))
            shadows += path(move(p, 0, 2.6), dark)
            faces += path(p, color)
            faces += path(op(p, move(p, 0, 1.2), D), light, ' fill-opacity="0.35"')  # светлый верх
    return shadows + faces


WHITE_DISC = dict(face="#e6e6e6", rim_bottom="#ededed", rim_top="#ffffff",
                  depth="#999999", depth_light="#b3b3b3")


def with_base(base, size=66):
    defs, body = base
    return svg(128, defs, body + mark_layers(size))


VARIANTS = {
    1: lambda: with_base(disc(WHITE_DISC), 72),
}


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
