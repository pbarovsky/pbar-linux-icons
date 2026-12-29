#!/usr/bin/env bash
# Ставит иконки трея Битрикс24 в стиле Neuwaita (custom/status/bitrix24-*.svg).
#
# Битрикс24 отдаёт в трей иконку двумя способами:
#  - непрочитанных нет: отдаёт только имя «bitrix24-<статус>». Его находит
#    тема иконок, а в pbar_icons эти иконки уже есть, скрипт для этого не нужен;
#  - есть непрочитанные: рисует счётчик поверх
#    /usr/share/icons/hicolor/apps/bitrix24-<статус>.png, кэширует в
#    ~/.cache/Bitrix24/bitrix24-<статус>-N.png и отдаёт путь к этому файлу.
#    Тема тут ни при чём, поэтому скрипт подменяет эти PNG на отрисованные
#    из тех же SVG (через dpkg-divert, чтобы обновления пакета их не затирали),
#    и чистит кэши.
#
#   b24-tray-icon.sh             подменить PNG
#   b24-tray-icon.sh --restart   то же и перезапустить Битрикс24 и панель Plasma
#   b24-tray-icon.sh --restore   вернуть оригинальные иконки
set -euo pipefail

SRC=$(cd "$(dirname "$(readlink -f "$0")")" && pwd)/custom/status
ICON_DIRS=(/usr/share/icons/hicolor/apps /usr/share/icons/hicolor/128x128/apps)
STATUSES=(online away break dnd offline)
# путь, который подменяла первая версия скрипта (на трей не влияет)
LEGACY=/opt/Bitrix24/files/bitrix24-online.png
CACHE=${XDG_CACHE_HOME:-$HOME/.cache}/Bitrix24
SIZE=128

restart=0 restore=0
for arg in "$@"; do
    case $arg in
        -r|--restart) restart=1 ;;
        --restore)    restore=1 ;;
        -h|--help)    sed -n '2,17p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
        *)            echo "Неизвестный параметр: $arg (см. --help)" >&2; exit 1 ;;
    esac
done

[[ -x /opt/Bitrix24/Bitrix24 ]] || { echo "Битрикс24 не найден в /opt/Bitrix24" >&2; exit 1; }

is_diverted() { command -v dpkg-divert >/dev/null && [[ -n $(dpkg-divert --list "$1") ]]; }

divert() {
    local f=$1
    if command -v dpkg-divert >/dev/null && dpkg -S "$f" >/dev/null 2>&1 && ! is_diverted "$f"; then
        sudo dpkg-divert --local --rename --divert "$f.orig" --add "$f" >/dev/null
    elif [[ -f $f && ! -f $f.orig ]]; then
        sudo cp -a "$f" "$f.orig"
    fi
}

undivert() {
    local f=$1
    if is_diverted "$f"; then
        sudo rm -f "$f"
        sudo dpkg-divert --local --rename --divert "$f.orig" --remove "$f" >/dev/null
    elif [[ -f $f.orig ]]; then
        sudo mv -f "$f.orig" "$f"
    fi
}

clear_cache() {
    rm -f "$CACHE"/bitrix24-*-*.png
    rm -f "${XDG_CACHE_HOME:-$HOME/.cache}"/icon-cache.kcache
}

restart_b24() {
    if pgrep -x Bitrix24 >/dev/null; then
        /opt/Bitrix24/Bitrix24 --shutdown >/dev/null 2>&1 || true
        for _ in {1..15}; do pgrep -x Bitrix24 >/dev/null || break; sleep 1; done
    fi
    clear_cache
    # plasmashell держит загруженные иконки в памяти
    if pgrep -x plasmashell >/dev/null; then
        systemctl --user restart plasma-plasmashell.service 2>/dev/null \
            || { kquitapp6 plasmashell >/dev/null 2>&1 || true; (setsid kstart plasmashell >/dev/null 2>&1 &); }
        sleep 3
    fi
    (cd /opt/Bitrix24 && setsid ./Bitrix24 >/dev/null 2>&1 &)
}

finish() {
    clear_cache
    if (( restart )); then
        restart_b24
        echo "Битрикс24 и панель перезапущены."
    else
        echo "Чтобы трей обновился, запустите скрипт с --restart (перезапустит Битрикс24 и панель)."
    fi
}

undivert "$LEGACY"

if (( restore )); then
    for d in "${ICON_DIRS[@]}"; do
        for s in "${STATUSES[@]}"; do undivert "$d/bitrix24-$s.png"; done
    done
    finish
    echo "Оригинальные иконки возвращены."
    exit 0
fi

# --- рендер -------------------------------------------------------------
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

render() {  # $1 = SVG, $2 = выходной PNG
    if   command -v rsvg-convert >/dev/null; then rsvg-convert -w $SIZE -h $SIZE "$1" -o "$2"
    elif command -v ksvgtopng6   >/dev/null; then ksvgtopng6 $SIZE $SIZE "$1" "$2"
    elif command -v ksvgtopng    >/dev/null; then ksvgtopng  $SIZE $SIZE "$1" "$2"
    elif command -v inkscape     >/dev/null; then inkscape -w $SIZE -h $SIZE -o "$2" "$1" >/dev/null 2>&1
    elif command -v magick       >/dev/null; then magick -background none -density 400 "$1" -resize ${SIZE}x$SIZE "$2"
    else
        echo "Нет конвертера SVG→PNG. Установите: sudo apt install librsvg2-bin" >&2
        exit 1
    fi
    [[ -s $2 ]] || { echo "Не удалось отрендерить $2" >&2; exit 1; }
}

for s in "${STATUSES[@]}"; do
    [[ -f $SRC/bitrix24-$s.svg ]] || { echo "Нет $SRC/bitrix24-$s.svg (запустите custom/bitrix24.py)" >&2; exit 1; }
    render "$SRC/bitrix24-$s.svg" "$tmp/$s.png"
done

# --- установка ----------------------------------------------------------
for d in "${ICON_DIRS[@]}"; do
    for s in "${STATUSES[@]}"; do
        f=$d/bitrix24-$s.png
        [[ -e $f || -e $f.orig ]] || continue
        divert "$f"
        sudo install -m 644 "$tmp/$s.png" "$f"
    done
done

finish
echo "Готово."
