# pbar_icons

Тема иконок для Linux, собранная из нескольких тем. Рассчитана на тёмное оформление (KDE Plasma или GNOME).

## Из чего состоит

| Что | Откуда |
|---|---|
| Иконки приложений и типов файлов, значки ProtonVPN в трее | [Neuwaita](https://github.com/codebyfog/Neuwaita) (продолжение [Neuwaita от RusticBard](https://github.com/RusticBard/Neuwaita)) |
| Папки, включая цветные и тематические | [MacTahoe](https://github.com/vinceliuice/MacTahoe-icon-theme) |
| Иконки архивов (zip, tar, 7z, rar и др.) | MacTahoe |
| Иконки Nautilus и Dolphin | голубая папка MacTahoe |
| Битрикс24 (приложение и значки статуса в трее), RSCode, Google Chrome (серый), Helium, Slack | свои, в стиле Neuwaita (`custom/`) |
| Монохромные иконки: трей (сеть, Bluetooth, звук, батарея, уведомления, буфер обмена…), кнопки в приложениях, `*-symbolic` | тонкие линии [Tabler Icons](https://tabler.io/icons) (`custom/symbolic.py`) |
| Монохромные иконки, для которых нет пары в Tabler | [Papirus-Dark](https://github.com/PapirusDevelopmentTeam/papirus-icon-theme) |
| Всё остальное | Papirus-Dark, затем breeze-dark и hicolor |

Монохромные иконки Papirus перекрашены в светлый цвет, чтобы их было видно на тёмном фоне.

В иконках нет обрезки (`clip-path`): она заранее вписана в саму геометрию. KDE рисует иконки через QtSvg, а он `clipPath` не поддерживает и выводит обрезаемые фигуры целиком. Например, у иконок типов файлов Neuwaita без этого закрашивается загнутый верхний правый угол.

Папки MacTahoe работают и в меню Dolphin «Цвет папки»: можно выбрать синюю, красную, коричневую и другие цвета, а также папки «Музыка», «Почта», «Архив» и т. д.

## Зависимости

Нужен установленный **Papirus** (вместе с ним ставится Papirus-Dark). Из него берутся иконки, которых нет в этой теме: приложения, не нарисованные в Neuwaita, значки трея, кнопки и т. п. Без Papirus тема тоже запустится, но многие иконки будут взяты из breeze или hicolor, а часть не найдётся вовсе.

Установка Papirus:

```
# Ubuntu / Debian
sudo apt install papirus-icon-theme

# Fedora
sudo dnf install papirus-icon-theme

# Arch
sudo pacman -S papirus-icon-theme
```

Ставить Neuwaita и MacTahoe не нужно: нужные иконки из них уже лежат в репозитории.

breeze-dark необязателен. В KDE он есть по умолчанию, а нужные из него иконки тоже скопированы в тему.

## Установка

KDE ищет темы иконок только в `~/.local/share/icons` и `/usr/share/icons`. Каталог `~/.icons` для KDE не подходит.

```
git clone https://github.com/pbarovsky/pbar-linux-icons.git ~/.local/share/icons/pbar_icons
```

Имя каталога должно быть `pbar_icons`: так тема называется в настройках.

## Как включить

**KDE Plasma:** Параметры системы → Внешний вид → Значки → pbar_icons.

Или из терминала:

```
/usr/lib/x86_64-linux-gnu/libexec/plasma-changeicons pbar_icons
```

На некоторых дистрибутивах путь другой, например `/usr/libexec/plasma-changeicons`.

Если после смены темы часть иконок осталась старой, очистите кэш и перезапустите панель:

```
rm -f ~/.cache/icon-cache.kcache
plasmashell --replace & disown
```

**GNOME:**

```
gsettings set org.gnome.desktop.interface icon-theme pbar_icons
```

**GTK-приложения в KDE:** в файлах `~/.config/gtk-3.0/settings.ini` и `~/.config/gtk-4.0/settings.ini` укажите:

```
gtk-icon-theme-name=pbar_icons
```

## Обновление

```
git -C ~/.local/share/icons/pbar_icons pull
```

## Пересборка

Тема собирается скриптом `build.py`. Пересобирать её нужно, только если вы меняете состав темы или обновляете исходные темы. Для обычной установки это не требуется.

Для сборки нужны Python 3, библиотека skia-pathops и установленные исходные темы.

skia-pathops нужна, чтобы вписать обрезку (`clip-path`) в геометрию иконок (см. `clipbake.py`):

```
# Ubuntu / Debian
sudo apt install python3-skia-pathops

# в остальных случаях
pip install skia-pathops
```

Пути к исходным темам указаны в начале `build.py`:

- `~/.local/share/icons/Neuwaita`: светлый вариант, тёмный (`Neuwaita-Dark`) не используется
- `~/.local/share/icons/MacTahoe` и `~/.local/share/icons/MacTahoe-dark`
- `~/.local/share/icons/Papirus-Dark`
- `/usr/share/icons/breeze-dark`

Neuwaita удобно держать git-клоном прямо в каталоге тем:

```
git clone https://github.com/codebyfog/Neuwaita.git ~/.local/share/icons/Neuwaita
```

Чтобы взять свежие иконки Neuwaita, обновите клон и пересоберите тему:

```
git -C ~/.local/share/icons/Neuwaita pull
./build.py
```

Запуск:

```
./build.py
```

Скрипт удаляет все каталоги с иконками и собирает их заново. Затем он вписывает обрезку в геометрию, пишет `index.theme` и обновляет `icon-theme.cache`, если установлен `gtk-update-icon-cache`.

Если какой-то файл обработать не удалось (например, в нём обрезается встроенная растровая картинка), скрипт оставит его как есть и выведет его имя.

### Почему в теме много копий иконок Papirus

KDE ищет иконку сначала целиком внутри основной темы. Если иконки с точным именем нет, KDE берёт из этой же темы похожую: вместо `audio-volume-high` подойдёт `audio-x-generic`. До Papirus он в этом случае уже не доходит. Поэтому такие иконки Papirus и breeze-dark скопированы в каталог `fallback/`, чтобы KDE находил их до того, как подставит неподходящую.

## Свои иконки

Иконки, которых нет в Neuwaita, нарисованы в его стиле (по [GUIDELINES.md](https://github.com/codebyfog/Neuwaita/blob/main/GUIDELINES.md)) и лежат в `custom/<категория>/`. При сборке они копируются в `scalable/<категория>/` и перекрывают одноимённые иконки Neuwaita.

Сейчас там Битрикс24:

- `apps/bitrix24-web.svg`: синяя плитка с облаком «24»; `apps/bitrix24.svg` — ссылка на неё;
- `apps/bitrix24-chat.svg`: зелёная плитка с репликой «24»;
- `status/bitrix24-online|away|break|dnd|offline.svg`: значки трея 32×32. Облако чисто белое, «24» в нём прорезаны насквозь, теней нет. Цветной только значок статуса справа вверху; «не в сети» — полупрозрачное облако без значка.

RSCode (`Icon=rscode`):

- `apps/rscode.svg` → `rscode-1.svg`: оранжевая плитка с тёмной капсулой.

Google Chrome, Helium и Slack устроены так же: рисунок лежит в `<имя>-N.svg`, а основная иконка — ссылка на него (номер задаёт `CHOSEN` в скрипте):

- `google-chrome.svg` → `google-chrome-2.svg`: серый диск со светлой «вертушкой»; `com.google.Chrome.svg` — ссылка на него;
- `helium.svg` → `helium-1.svg`: синяя плитка со свечением и звездой из Papirus;
- `slack.svg` → `slack-1.svg`: белый диск; `com.slack.Slack.svg` — ссылка на него.

Ярлык Slack из пакета указывает прямо на `/usr/share/pixmaps/slack.png`, поэтому для темы нужен локальный ярлык `~/.local/share/applications/slack.desktop` с `Icon=slack`.

Иконки генерируют скрипты `custom/<имя>.py` (нужен python3-skia-pathops), общие заготовки лежат в `custom/neuwaita.py`. Чтобы попробовать другой вариант, добавьте его в словарь `VARIANTS` скрипта под новым номером и поменяйте `CHOSEN`. Чтобы что-то поменять, правьте нужный скрипт, затем запустите его и `./build.py`. В этих иконках нет `filter`, `mask` и `clipPath`: KDE их не рисует.

### Тонкие символьные иконки (Tabler)

Значки трея, панели и кнопок нарисованы тонкими линиями [Tabler Icons](https://tabler.io/icons) (их же использует Noctalia). Скрипт `custom/symbolic.py` переводит линии в заливку (перо 1.5 на сетке 24, то есть 1 пиксель при 16 px). Так значки перекрашиваются под цвет темы и в KDE, и в GTK. Результат лежит в `scalable/symbolic/`.

- Какое имя каким значком рисовать, задаёт список правил `RULES` в начале скрипта: регулярное выражение для имени (без `-symbolic`) и имя иконки Tabler. Срабатывает первое подходящее правило.
- Все рисунки приводятся к одному зрительному размеру: большая сторона `SIZE` (14,5 из 24), у вытянутых фигур (Wi-Fi, батарея) чуть больше. Толщина линии при этом не меняется. Уровни одного значка (Wi-Fi, громкость, батарея, мобильная сеть) масштабируются по общему образцу (`FAMILIES`), чтобы рисунок не прыгал при смене уровня.
- Свои рисунки, которых нет в Tabler (например, `volume-1` для тихой громкости), задаются в словаре `EXTRA`.
- Имена `*-symbolic` заменяются всегда.
- Имена без суффикса заменяются, только если в Papirus или breeze они и так монохромные. Цветные иконки приложений, папок и устройств не трогаются.
- Имена, для которых правила нет, остаются из Papirus.

В `custom/tabler/` лежат только нужные иконки Tabler и их лицензия (MIT). Если вы добавили правило с новой иконкой, обновите набор из [архива @tabler/icons](https://www.npmjs.com/package/@tabler/icons):

```
./custom/symbolic.py --vendor <распакованный архив>/package/icons/outline
./build.py
```

### Трей Битрикс24

Без непрочитанных Битрикс24 просит у темы иконку по имени (`bitrix24-online` и т. п.), и её находит pbar_icons. С непрочитанными он рисует счётчик поверх PNG из `/usr/share/icons/hicolor/` и тему не спрашивает. Эти PNG подменяет `b24-tray-icon.sh`, отрисовывая их из тех же SVG:

```
./b24-tray-icon.sh --restart   # подменить PNG и перезапустить Битрикс24 и панель
./b24-tray-icon.sh --restore   # вернуть оригинальные PNG
```

Скрипту нужны `sudo` и `rsvg-convert` (`sudo apt install librsvg2-bin`). После изменения иконок запустите его снова.

## Лицензия

Neuwaita, MacTahoe и Papirus распространяются под GNU GPL v3, поэтому эта тема тоже распространяется под GPL v3 (см. `LICENSE`). Авторские права на иконки принадлежат авторам исходных тем.

Tabler Icons © Paweł Kuna распространяются под лицензией MIT (см. `custom/tabler/LICENSE`).

Многие иконки приложений — это перерисованные логотипы сторонних программ и сервисов. Логотипы, названия и товарные знаки принадлежат их владельцам и используются только для того, чтобы обозначить соответствующие приложения. Лицензия GPL v3 распространяется на саму тему, но не на чужие товарные знаки.
