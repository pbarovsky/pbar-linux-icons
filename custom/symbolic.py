#!/usr/bin/env python3
"""Тонкие символьные иконки из Tabler Icons (https://tabler.io/icons, MIT).

Заменяют толстые монохромные иконки Papirus: трей и панель (сеть, Bluetooth,
звук, батарея, уведомления, буфер обмена…), действия в приложениях
(копировать, вставить, найти, назад…), а также *-symbolic для мест,
устройств и типов файлов.

Линии Tabler (сетка 24, перо STROKE, скруглённые концы) переводятся
в заливку: так иконки одинаково перекрашиваются и в KDE (ColorScheme-Text),
и в GTK (тот перекрашивает символьные иконки только заливкой).

Какие имена получают иконки:
  - <имя>-symbolic — для всех имён, найденных правилами ниже;
  - <имя> без суффикса — только если в Papirus эта иконка и так монохромная
    (каталоги panel, actions, symbolic). Цветные папки, устройства и типы
    файлов больших размеров не трогаются.
Имена, для которых правила нет, остаются из Papirus.

Использование из build.py: symbolic.generate(out_dir, papirus_dir, colored).
Обновить набор Tabler в custom/tabler/ (только используемые иконки):
  ./custom/symbolic.py --vendor <распакованный @tabler/icons>/icons/outline
"""
import re
import shutil
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pathops  # noqa: E402
from clipbake import fmt_d, shape_geometry, tag  # noqa: E402

HERE = Path(__file__).resolve().parent
TABLER = HERE / "tabler"
STROKE = 1.5          # толщина пера на сетке 24: в 16 px это 1 пиксель
SIZE = 14.5           # большая сторона рисунка на сетке 24 (у Tabler ~18)
MAX_SIZE = 17         # больше не бывает даже у вытянутых
# Уровни одного значка масштабируются и ставятся по общему образцу,
# чтобы при смене уровня рисунок не прыгал
FAMILIES = [
    (r"wifi(-\d)?", "wifi"),
    (r"volume(-\d)?", "volume"),
    (r"antenna-bars-.*", "antenna-bars-5"),
    (r"battery(-\d|-charging|-exclamation|-off)?", "battery-4"),
]
COLOR = "#dedede"     # цвет по умолчанию (там, где никто не перекрашивает)

# ------------------------------------------------------------------ правила
# Ключ — имя без -symbolic, -rtl и -panel; значение — иконка Tabler.
# Порядок важен: срабатывает первое подходящее правило.
RULES = [
    # --- звук
    (r"audio-volume-(muted.*headphones|off-headphones)", "headphones-off"),
    (r"audio-volume-headphones", "headphones"),
    (r"audio-volume-(muted.*|off|zero)", "volume-off"),
    (r"audio-volume-(high.*|overamplified.*)", "volume"),
    (r"audio-volume-medium.*", "volume-2"),
    (r"audio-volume-low.*", "volume-1"),
    (r"(microphone-sensitivity-(muted|none)|microphone-(disabled|hardware-disabled|off)|"
     r"audio-input-microphone-(muted|off|disabled))", "microphone-off"),
    (r"(microphone(-sensitivity-.*)?|audio-input-microphone(-.*)?|mic-.*)", "microphone"),
    (r"(audio-headphones.*|headphones)", "headphones"),
    (r"(audio-headset.*|headset)", "headset"),
    (r"(audio-speakers?.*|audio-card.*|speaker.*)", "device-speaker"),
    (r"(audio-x-generic|audio-.*-generic|media-album-track|emblem-music|folder-music|"
     r"view-media-track|media-track.*)", "music"),
    # --- Wi-Fi и сеть
    (r"network-wireless-(disabled|off|offline|disconnected|hardware-disabled|no-route|error)", "wifi-off"),
    (r"(network-wireless-(signal-excellent.*|secure-signal-excellent|100.*|80.*|connected(-100|-80)?)|"
     r"nm-signal-100.*)", "wifi"),
    (r"(network-wireless-(signal-good.*|secure-signal-good|60.*|connected-(75|60))|nm-signal-75.*)", "wifi-2"),
    (r"(network-wireless-(signal-(ok|low).*|secure-signal-(ok|low)|(40|20).*|connected-(50|40|25|20))|"
     r"nm-signal-(50|25).*)", "wifi-1"),
    (r"(network-wireless-(signal-(none|weak).*|secure-signal-none|0.*|connected-0+)|nm-signal-0+.*)", "wifi-0"),
    (r"network-wireless-hotspot", "access-point"),
    (r"network-wireless-bluetooth", "bluetooth"),
    (r"(network-wireless.*|nm-device-wireless|notification-network-wireless)", "wifi"),
    (r"notification-network-wireless-disconnected", "wifi-off"),
    (r"network-wired-(disconnected|offline|unavailable|error|no-route)", "network-off"),
    (r"(network-wired.*|nm-device-wired.*|network-wired)", "network"),
    (r"(network-vpn-(disconnected|offline|error|no-route))", "shield-off"),
    (r"(network-vpn.*|nm-vpn.*|vpn.*)", "shield-lock"),
    (r"network-cellular-(signal-)?excellent.*", "antenna-bars-5"),
    (r"network-cellular-(signal-)?good.*", "antenna-bars-4"),
    (r"network-cellular-(signal-)?ok.*", "antenna-bars-3"),
    (r"network-cellular-(signal-)?(low|weak).*", "antenna-bars-2"),
    (r"network-cellular-(signal-)?none.*", "antenna-bars-1"),
    (r"network-cellular-(offline|disabled|hardware-disabled|no-route|error|disconnected).*", "antenna-bars-off"),
    (r"(network-cellular.*|nm-tech-.*|nm-mb-roam|nm-wwan-tower|nm-device-wwan)", "antenna-bars-5"),
    # Plasma: Bluetooth, мобильная сеть и «в самолёте» тоже зовутся network-*
    (r"network-bluetooth-(inactive|disabled|offline).*", "bluetooth-off"),
    (r"network-bluetooth-activated.*", "bluetooth-connected"),
    (r"network-bluetooth.*", "bluetooth"),
    (r"network-flightmode-on.*", "plane"),
    (r"network-flightmode-off.*", "plane-off"),
    (r"network-mobile-0(-.*)?", "antenna-bars-1"),
    (r"network-mobile-20(-.*)?", "antenna-bars-2"),
    (r"network-mobile-(40|60)(-.*)?", "antenna-bars-3"),
    (r"network-mobile-80(-.*)?", "antenna-bars-4"),
    (r"network-mobile-100(-.*)?", "antenna-bars-5"),
    (r"network-mobile-off.*", "antenna-bars-off"),
    (r"(network-mobile.*|network-modem)", "antenna-bars-5"),
    (r"network-(unavailable|disconnected)", "network-off"),
    (r"nm-no-connection", "network-off"),
    (r"nm-adhoc", "affiliate"),
    (r"network-transmit-receive", "arrows-up-down"),
    (r"network-transmit", "arrow-up"),
    (r"network-receive", "arrow-down"),
    (r"network-(idle|connect)", "plug-connected"),
    (r"network-disconnect", "plug-connected-x"),
    (r"network-(offline|error)", "world-off"),
    (r"(network-workgroup|network-server|network-server-.*)", "server"),
    (r"(network-.*|preferences-system-network.*)", "network"),
    (r"airplane-mode-(disabled|off)", "plane-off"),
    (r"(airplane-mode.*|airplane)", "plane"),
    # --- Bluetooth
    (r"bluetooth-(disabled|offline|disconnected|hardware-disabled|off)", "bluetooth-off"),
    (r"bluetooth-(active|paired|connected)", "bluetooth-connected"),
    (r"bluetooth.*", "bluetooth"),
    # --- батарея
    (r"(battery-.*charging.*|battery-charging.*)", "battery-charging"),
    (r"battery-(missing|unavailable)", "battery-off"),
    (r"(battery-(caution|empty|level-0|000|010).*|notification-battery-caution|battery-low-caution)", "battery-exclamation"),
    (r"battery-(level-(10|20)|020|030|low).*", "battery-1"),
    (r"battery-(level-(30|40|50)|040|050|medium).*", "battery-2"),
    (r"battery-(level-(60|70)|060|070|good).*", "battery-3"),
    (r"(battery-(level-(80|90|100)|080|090|100|full|charged).*|battery_(full|charged))", "battery-4"),
    (r"(battery-ac-adapter|ac-adapter)", "plug"),
    (r"(battery|battery-.*)", "battery-3"),
    # --- уведомления
    (r"notification-(disabled.*|off)|notifications-disabled", "bell-off"),
    (r"notification-(active|new)", "bell-ringing"),
    (r"(notification|notifications|notifications-applet|notification-inactive|"
     r"preferences-desktop-notification.*)", "bell"),
    # --- буфер обмена
    (r"(klipper|edit-paste.*|clipboard|gtk-paste|paste)", "clipboard"),
    # --- яркость, ночной режим
    (r"(display-brightness-off|brightness-off)", "sun-off"),
    (r"(display-brightness-low|brightness-low|display-brightness-medium|brightness-medium)", "sun-low"),
    (r"(display-brightness.*|brightness|brightness-high|video-display-brightness|brightnesssettings)", "sun"),
    (r"(keyboard-brightness|input-keyboard-brightness)", "bulb"),
    (r"(night-light-(disabled|off|inactive).*|redshift-status-off)", "moon-off"),
    (r"(night-light.*|redshift-status-on|weather-clear-night.*|weather-night.*)", "moon"),
    (r"redshift-status-day", "sun"),
    (r"caffeine-cup-full", "coffee"),
    (r"caffeine-cup-empty", "coffee-off"),
    # --- ввод
    (r"(touchpad[-_]disabled|input-touchpad-off|notification-touchpad-disabled|touchpad-indicator-light-disabled)",
     "hand-finger-off"),
    (r"(touchpad.*|input-touchpad.*|notification-input-touchpad)", "hand-finger"),
    (r"(input-keyboard-virtual-off|keyboard-hide)", "keyboard-off"),
    (r"(input-keyboard.*|keyboard.*|preferences-desktop-keyboard.*)", "keyboard"),
    (r"input-mouse.*", "mouse"),
    (r"input-gaming.*", "device-gamepad-2"),
    (r"input-tablet.*", "device-tablet"),
    (r"input-dialpad", "dialpad"),
    (r"input-caps-on", "arrow-big-up-line"),
    (r"input-num-on", "number-1"),
    # --- питание и сеанс
    (r"(system-shutdown.*restart|system-reboot|system-restart.*|view-refresh|view-reload|reload|refresh)",
     "refresh"),
    (r"(system-shutdown.*|system-power.*|power|application-exit|gnome-shutdown)", "power"),
    (r"(system-log-out|application-logout)", "logout"),
    (r"(system-lock-screen|lock|object-locked|changes-prevent|channel-secure|mail-encrypted.*|"
     r"document-encrypt(ed)?|security-high|plasmavault)", "lock"),
    (r"(object-unlocked|changes-allow|channel-insecure|unlock|document-decrypt)", "lock-open"),
    (r"(system-suspend-hibernate|system-hibernate)", "moon-stars"),
    (r"system-suspend", "zzz"),
    (r"(system-switch-user|system-users|system-user-list|user-group-properties|users)", "users"),
    (r"power-profile-performance", "rocket"),
    (r"power-profile-power-saver", "leaf"),
    (r"power-profile-balanced", "scale"),
    (r"(system-software-install|package-x-generic|package|application-x-deb|application-x-rpm)", "package"),
    (r"(system-software-update.*|software-update-.*|system-upgrade|update-.*)", "download"),
    (r"(system-search|edit-find.*|search|find)", "search"),
    (r"(system-help|help-contents|help-browser|help-faq|dialog-question|help)", "help-circle"),
    (r"(help-about|dialog-information|documentinfo|user-info|info)", "info-circle"),
    (r"(dialog-warning|weather-severe-alert|warning)", "alert-triangle"),
    (r"(dialog-error|process-error|emblem-important|error|process-syncing-error|printer-error)",
     "alert-circle"),
    (r"(dialog-password.*|password|auth-.*)", "key"),
    (r"system-run", "rocket"),
    (r"(system-file-manager.*|file-manager)", "folder"),
    # --- пользователь и статусы
    (r"(user-available|user-online)", "user-check"),
    (r"(user-away|user-idle)", "clock"),
    (r"user-busy", "circle-minus"),
    (r"user-invisible", "eye-off"),
    (r"user-offline", "user-off"),
    (r"(user-home|go-home.*|home)", "home"),
    (r"user-desktop", "device-desktop"),
    (r"user-trash-full", "trash-x"),
    (r"(user-trash|trash-empty|edit-delete.*|delete|mail-deleted|list-remove-all)", "trash"),
    (r"(user-bookmarks|bookmarks.*)", "bookmarks"),
    (r"(bookmark-new|bookmark-add|bookmarks-new)", "bookmark-plus"),
    (r"(bookmark.*)", "bookmark"),
    (r"(user-group-new)", "users-plus"),
    (r"(user-group-delete)", "users-minus"),
    (r"(list-add-user|contact-new|user-new)", "user-plus"),
    (r"(list-remove-user|user-delete)", "user-minus"),
    (r"(user-identity|user-properties|avatar-default|system-user-prompt|user.*)", "user"),
    # --- устройства
    (r"(computer-laptop|laptop)", "device-laptop"),
    (r"(computer|video-display|monitor|display|video-single-display|preferences-desktop-display.*)",
     "device-desktop"),
    (r"video-joined-displays", "devices"),
    (r"(phone|smartphone|multimedia-player.*)", "device-mobile"),
    (r"(tablet|pda)", "device-tablet"),
    (r"(printer-.*|printer|document-print.*|print)", "printer"),
    (r"(scanner.*)", "scan"),
    (r"(camera-off|camera-disabled|camera-hardware-disabled)", "camera-off"),
    (r"(camera-web|camera-on|camera-ready)", "device-computer-camera"),
    (r"camera-switch", "camera-rotate"),
    (r"(camera-video|video-x-generic|folder-videos|emblem-videos|media-video.*|video.*)", "movie"),
    (r"(camera-photo|camera|applets-screenshooter|screenshot)", "camera"),
    (r"(drive-removable-media.*|media-removable|drive-harddisk-usb|media-flash)", "device-usb"),
    (r"(drive-optical|media-optical.*|media-import-audio-cd|disc)", "disc"),
    (r"media-floppy", "device-floppy"),
    (r"(media-tape)", "device-audio-tape"),
    (r"drive-multidisk", "stack-2"),
    (r"(drive-harddisk.*|drive-.*|harddisk)", "database"),
    (r"(modem|router)", "router"),
    (r"(media-zip|application-x-archive|application-zip|package-x-archive)", "file-zip"),
    # --- мультимедиа
    (r"(media-playback-pause.*|media-pause)", "player-pause"),
    (r"(media-playback-stop.*|media-stop)", "player-stop"),
    (r"(media-playback-start|media-playback-playing|media-play|media-playlist-play)", "player-play"),
    (r"media-skip-forward", "player-skip-forward"),
    (r"media-skip-backward", "player-skip-back"),
    (r"(media-seek-forward|media-forward)", "player-track-next"),
    (r"(media-seek-backward|media-rewind)", "player-track-prev"),
    (r"media-record", "player-record"),
    (r"media-eject", "player-eject"),
    (r"(media-playlist-no-shuffle)", "arrows-right"),
    (r"(media-playlist-shuffle|media-random-.*)", "arrows-shuffle"),
    (r"(media-playlist-repeat-(one|song)|media-repeat-(single|track.*)|media-repeat-track-amarok)",
     "repeat-once"),
    (r"(media-playlist-no-repeat|media-repeat-none)", "repeat-off"),
    (r"(media-playlist-repeat.*|media-repeat.*|media-playlist-(consecutive|normal))", "repeat"),
    (r"(media-album-cover.*|media-default-album)", "album"),
    (r"media-view-subtitles", "badge-cc"),
    (r"(media-eq|view-media-equalizer|audio-eq)", "adjustments-horizontal"),
    # --- правка
    (r"(edit-copy|copy|folder-copy|window-duplicate|edit-duplicate|edit-clone)", "copy"),
    (r"(edit-cut|cut)", "cut"),
    (r"(edit-undo-history|view-history|document-open-recent|folder-open-recent|history)", "history"),
    (r"(edit-undo|undo)", "arrow-back-up"),
    (r"(edit-redo|redo)", "arrow-forward-up"),
    (r"(edit-select-all.*|select-all)", "select-all"),
    (r"(edit-select.*)", "pointer"),
    (r"(edit-clear-(all|history|list))", "clear-all"),
    (r"(edit-clear.*|clear)", "backspace"),
    (r"(edit-rename|rename)", "cursor-text"),
    (r"(edit-comment|comment)", "message"),
    (r"(edit-link|insert-link|emblem-symbolic-link|link)", "link"),
    (r"(edit-tag|mail-tagged|folder-tag|tag.*)", "tag"),
    (r"(edit-flag|mail-flag(ged)?|mail-mark-important|flag.*)", "flag"),
    (r"(edit-download|document-download|download)", "download"),
    (r"(edit-move|transform-move|object-move)", "arrows-move"),
    (r"(edit-entry|document-edit.*|accessories-text-editor|text-editor|edit)", "edit"),
    (r"(edit-table-.*|insert-table|x-office-spreadsheet.*|table.*)", "table"),
    (r"(edit-image-face-.*)", "face-id"),
    (r"(edit-add|list-add.*|add|tab-new|list-resource-add|value-increase)", "plus"),
    (r"(list-remove.*|remove|value-decrease|window-minimize)", "minus"),
    (r"list-drag-handle", "grip-horizontal"),
    # --- документы
    (r"(document-new.*|file-new)", "file-plus"),
    (r"(document-open.*|folder-open|folder-visiting|open)", "folder-open"),
    (r"(document-save.*|save)", "device-floppy"),
    (r"(document-print-preview|document-preview.*|view-preview|preview)", "eye"),
    (r"(document-properties|properties)", "file-info"),
    (r"(document-close)", "file-x"),
    (r"(document-export.*|export)", "file-export"),
    (r"(document-import.*|import)", "file-import"),
    (r"(document-send|mail-send.*|mail-sent|mail-folder-sent|mail-queue|mail-outbox|mail-folder-outbox|"
     r"send-to|send)", "send"),
    (r"(document-share|emblem-shared|folder-publicshare|share)", "share"),
    (r"(document-revert.*|revert)", "restore"),
    (r"(document-page-setup)", "file-settings"),
    (r"(document-multiple)", "files"),
    (r"(document-replace|edit-find-replace)", "replace"),
    (r"(document-swap)", "arrows-exchange"),
    (r"(document-sign.*|mail-signed.*|document-edit-sign.*)", "signature"),
    (r"(text-x-generic|x-office-document.*|text-.*|emblem-documents|folder-documents|document.*)", "file-text"),
    # --- переходы
    (r"(go-up.*|go-parent-folder|pan-up)", "arrow-up"),
    (r"(go-down.*|pan-down)", "arrow-down"),
    (r"(go-first.*)", "arrow-bar-to-left"),
    (r"(go-last.*)", "arrow-bar-to-right"),
    (r"(go-top)", "arrow-bar-to-up"),
    (r"(go-bottom)", "arrow-bar-to-down"),
    (r"(go-previous.*|go-left|window-previous)", "arrow-left"),
    (r"(go-next.*|go-right|window-next)", "arrow-right"),
    (r"(go-jump-today|go-today|appointment-.*|x-office-calendar.*|view-calendar.*|calendar.*|"
     r"mail-invitation|mail-meeting-request-reply)", "calendar"),
    (r"(go-jump.*)", "arrow-forward"),
    # --- вид
    (r"(view-fullscreen|fullscreen|zoom-fullscreen)", "maximize"),
    (r"(view-restore|view-unfullscreen)", "minimize"),
    (r"(view-list-tree|view-process-tree|view-list-tree)", "list-tree"),
    (r"(view-list-details|view-list-text|view-list|view-list-compact|format-list-unordered|list)", "list"),
    (r"(view-list-icons|view-grid|view-app-grid|view-icons|view-list-icons-.*|grid)", "layout-grid"),
    (r"(view-sort-ascending.*|sort-ascending)", "sort-ascending"),
    (r"(view-sort-descending.*|sort-descending|view-sort.*)", "sort-descending"),
    (r"(view-filter|filter.*)", "filter"),
    (r"(view-more-horizontal|overflow-menu-horizontal)", "dots"),
    (r"(view-more|overflow-menu|view-more-vertical)", "dots-vertical"),
    (r"(view-pin|window-pin|pin)", "pin"),
    (r"(window-unpin|unpin)", "pinned-off"),
    (r"(view-hidden|eye-not-looking|hint|visibility-off)", "eye-off"),
    (r"(view-visible|visibility|eye)", "eye"),
    (r"(view-split-left-right|view-dual|view-split-left-right.*)", "layout-columns"),
    (r"(view-split-top-bottom.*)", "layout-rows"),
    (r"(view-sidebar.*|sidebar-show.*|view-left-.*|view-right-.*|sidebar.*)", "layout-sidebar"),
    (r"(view-statistics|office-chart.*)", "chart-bar"),
    (r"(view-time-schedule|appointment-soon|alarm.*|preferences-system-time.*)", "clock"),
    (r"(view-task.*|checkbox.*|selection-mode)", "checkbox"),
    (r"(view-certificate.*|application-certificate|certificate)", "certificate"),
    (r"(view-conversation-balloon|mail-thread-.*|chat.*|im-.*)", "messages"),
    (r"(view-close|window-close|tab-close|dialog-close|dialog-cancel|process-stop|dialog-no|"
     r"edit-delete-remove|close)", "x"),
    (r"(zoom-in.*)", "zoom-in"),
    (r"(zoom-out.*)", "zoom-out"),
    (r"(zoom-original|zoom-(1-to-2|2-to-1|double-size|half-size))", "zoom-reset"),
    (r"(zoom-.*)", "zoom-scan"),
    # --- окна, меню, настройки
    (r"(window-maximize.*)", "square"),
    (r"(window-restore.*)", "squares"),
    (r"(window-new|application-x-executable|application-x-sharedlib)", "app-window"),
    (r"(window-pop-out|external-link)", "external-link"),
    (r"(window-shade)", "chevron-up"),
    (r"(window-unshade)", "chevron-down"),
    (r"(window-keep-above)", "arrow-bar-up"),
    (r"(window-keep-below)", "arrow-bar-down"),
    (r"(application-menu|open-menu|show-menu|hamburger|menu)", "menu-2"),
    (r"(configure.*|settings|preferences-system|preferences-other|emblem-system|gtk-preferences|"
     r"systemsettings|games-config-options|preferences-desktop|applications-system|setup)", "settings"),
    (r"(dialog-ok.*|dialog-apply|dialog-yes|object-select|checkmark|emblem-ok|emblem-default|"
     r"process-completed|check|object-select)", "check"),
    (r"(process-syncing.*|emblem-synchronizing|sync.*|folder-sync)", "refresh"),
    # --- почта
    (r"(mail-mark-read|mail-read|mail-open-multiple|mail-replied)", "mail-opened"),
    (r"(mail-reply-all.*)", "arrow-back-up-double"),
    (r"(mail-reply.*|mail-replied)", "arrow-back-up"),
    (r"(mail-forward.*)", "arrow-forward-up"),
    (r"(mail-attachment|attachment|paperclip)", "paperclip"),
    (r"(mail-mark-junk|mail-spam)", "ban"),
    (r"(mail-mark-notjunk)", "mail-check"),
    (r"(mail-archive|archive)", "archive"),
    (r"(mail-inbox|mail-folder-inbox|mail-receive|mail-send-receive)", "inbox"),
    (r"(mail-message-new.*|mail-new)", "mail-plus"),
    (r"(mail-.*|internet-mail|mail|emblem-mail)", "mail"),
    # --- форматирование
    (r"format-text-bold", "bold"),
    (r"format-text-italic", "italic"),
    (r"format-text-underline", "underline"),
    (r"format-text-strikethrough", "strikethrough"),
    (r"format-justify-left", "align-left"),
    (r"format-justify-center", "align-center"),
    (r"format-justify-right", "align-right"),
    (r"format-justify-fill", "align-justified"),
    (r"format-indent-more", "indent-increase"),
    (r"format-indent-less", "indent-decrease"),
    (r"format-list-ordered", "list-numbers"),
    (r"format-text-direction-rtl", "text-direction-rtl"),
    (r"format-text-direction-ltr", "text-direction-ltr"),
    (r"(format-font-size-more|format-text-larger)", "text-increase"),
    (r"(format-font-size-less|format-text-smaller)", "text-decrease"),
    (r"format-text-subscript", "subscript"),
    (r"format-text-superscript", "superscript"),
    (r"(format-text-uppercase|format-text-capitalize)", "letter-case-upper"),
    (r"format-text-lowercase", "letter-case-lower"),
    (r"(format-text-color|format-fill-color|color-.*|preferences-color.*|fill-color)", "palette"),
    (r"(font-x-generic|preferences-desktop-font|insert-text|draw-text|format-text.*|font.*)", "typography"),
    # --- объекты и рисование
    (r"(object-rotate-left|rotate-left|transform-rotate-left)", "rotate"),
    (r"(object-rotate-right|rotate-right|transform-rotate.*|rotation.*)", "rotate-clockwise"),
    (r"(object-flip-horizontal)", "flip-vertical"),
    (r"(object-flip-vertical)", "flip-horizontal"),
    (r"(draw-brush|paintbrush)", "brush"),
    (r"(draw-pencil|draw-freehand|pencil)", "pencil"),
    (r"(draw-eraser|document-cleanup|eraser)", "eraser"),
    (r"(draw-rectangle|draw-square)", "square"),
    (r"(draw-ellipse|draw-circle)", "circle"),
    (r"(draw-line)", "line"),
    (r"(draw-polygon.*)", "polygon"),
    (r"(draw-arrow.*)", "arrow-up-right"),
    (r"(transform-crop.*|image-crop|crop)", "crop"),
    (r"(transform-scale.*|image-resize.*|resize)", "resize"),
    (r"(color-picker|color-select|colorpicker)", "color-picker"),
    (r"(insert-image|image-x-generic|folder-pictures|emblem-photos|image-.*|photo.*|"
     r"preferences-desktop-wallpaper)", "photo"),
    (r"(insert-object)", "square-plus"),
    (r"(face-smile.*|insert-emoticon|emoji.*)", "mood-smile"),
    (r"(face-sad.*)", "mood-sad"),
    (r"(face-.*)", "mood-happy"),
    # --- места и типы файлов
    (r"(folder-new|folder_new)", "folder-plus"),
    (r"(folder-saved-search)", "folder-search"),
    (r"(folder-move)", "folder-symlink"),
    (r"(folder-download)", "download"),
    (r"(folder-templates|x-office-template|template.*)", "template"),
    (r"(folder-remote|folder-cloud|weather-overcast|weather-few-clouds.*|weather-clouds.*|cloud)", "cloud"),
    (r"(folder.*|inode-directory)", "folder"),
    (r"(x-office-presentation.*|presentation)", "presentation"),
    (r"(application-pdf|pdf)", "file-type-pdf"),
    (r"(application-x-addon|addon|plugin)", "puzzle"),
    (r"(application-x-firmware|cpu|processor)", "cpu"),
    (r"(memory)", "device-sd-card"),
    (r"(application-rss.*|rss)", "rss"),
    (r"(text-x-script|application-x-shellscript|text-x-.*code|code)", "code"),
    (r"(utilities-terminal|terminal)", "terminal-2"),
    (r"(web-browser|applications-internet|internet|globe|world)", "world"),
    (r"(accessories-calculator|calculator)", "calculator"),
    (r"(start-here)", "layout-grid"),
    # --- погода
    (r"(weather-clear|weather-sunny)", "sun"),
    (r"(weather-fog|weather-mist)", "mist"),
    (r"(weather-showers.*|weather-rain.*|weather-drizzle)", "cloud-rain"),
    (r"(weather-snow.*|weather-hail|weather-freezing.*)", "snowflake"),
    (r"(weather-storm.*|weather-thunder.*)", "cloud-storm"),
    (r"(weather-windy|weather-wind.*)", "wind"),
    (r"(weather-.*)", "cloud"),
    # --- разное
    (r"(call-start|phone-call|call)", "phone"),
    (r"(call-stop)", "phone-off"),
    (r"(call-incoming)", "phone-incoming"),
    (r"(call-outgoing)", "phone-outgoing"),
    (r"(call-missed)", "phone-x"),
    (r"(address-book.*|x-office-address-book)", "address-book"),
    (r"(find-location|mark-location|location-services-active|gps.*|location.*)", "map-pin"),
    (r"(location-services-disabled)", "map-pin-off"),
    (r"(starred|semi-starred|non-starred|emblem-favorite|favorite.*|rating.*)", "star"),
    (r"(security-medium|security-low|shield.*)", "shield"),
    (r"(tools-check-spelling|spellcheck.*)", "text-spellcheck"),
    (r"(preferences-desktop-locale.*|locale|language)", "language"),
    (r"(preferences-desktop-accessibility.*|accessibility.*)", "accessible"),
    (r"(preferences-desktop-theme.*|preferences-desktop-appearance.*|appearance)", "palette"),
    (r"(preferences-system-privacy.*|privacy)", "shield-lock"),
    (r"(content-loading|process-working)", "loader-2"),
    (r"(timer.*|stopwatch.*)", "stopwatch"),
    (r"(pan-start)", "chevron-left"),
    (r"(pan-end)", "chevron-right"),
    (r"(rotation-locked)", "lock"),
]
COMPILED = [(re.compile(rf"(?:{p})"), t) for p, t in RULES]

# Свои рисунки в духе Tabler (недостающие уровни): имя -> контуры на сетке 24
SPEAKER = ("M6 15h-2a1 1 0 0 1 -1 -1v-4a1 1 0 0 1 1 -1h2l3.5 -4.5a.8 .8 0 0 1 1.5 .5"
           "v14a.8 .8 0 0 1 -1.5 .5l-3.5 -4.5")
EXTRA = {
    "volume-1": [SPEAKER, "M15 10.5a2 2 0 0 1 0 3"],
}

# Не трогаем: анимации и логотипы, которые лучше оставить как есть
SKIP = re.compile(r"(process-working|start-here.*-(debian|ubuntu|arch|kde|gnome).*|"
                  r".*-(amarok|kde|plasma)-.*|org\..*|com\..*|io\..*)")
# «Справа налево»: эти значки зеркалим
RTL_SUFFIX = re.compile(r"(-symbolic)?-rtl$")


def normalize(name):
    """(основа имени, нужно ли зеркалить)."""
    n = name
    if n.endswith("-symbolic"):
        n = n[: -len("-symbolic")]
    rtl = bool(RTL_SUFFIX.search(n))
    n = RTL_SUFFIX.sub("", n)
    if n.endswith("-symbolic"):
        n = n[: -len("-symbolic")]
    for suffix in ("-panel", "-ltr"):
        if n.endswith(suffix):
            n = n[: -len(suffix)]
    return n, rtl


def target(name):
    base, rtl = normalize(name)
    if SKIP.fullmatch(base):
        return None, rtl
    for rx, t in COMPILED:
        if rx.fullmatch(base):
            return t, rtl
    return None, rtl


# ------------------------------------------------------------- преобразование
def source(t):
    """Корень SVG рисунка t (из custom/tabler или EXTRA) либо None."""
    if t in EXTRA:
        paths = "".join(f'<path d="{d}"/>' for d in EXTRA[t])
        return ET.fromstring(f'<svg xmlns="http://www.w3.org/2000/svg">{paths}</svg>')
    src = TABLER / f"{t}.svg"
    return ET.parse(src).getroot() if src.exists() else None


def raw_shapes(root):
    """[(геометрия без пера, залита ли)] из SVG Tabler."""
    shapes = []
    for el in root.iter():
        if tag(el) not in ("path", "circle", "rect", "line", "polyline", "polygon", "ellipse"):
            continue
        if el.get("stroke") == "none" and el.get("fill") in (None, "none"):
            continue  # служебный прямоугольник 24×24
        g = shape_geometry(el)
        g.convertConicsToQuads()
        shapes.append((g, el.get("fill") == "currentColor"))
    return shapes


def fit(shapes):
    """(масштаб, сдвиг x, сдвиг y), приводящие рисунок к одному зрительному размеру.

    У Tabler все значки вписаны в квадрат ~18 из 24, поэтому плоские и узкие
    (Wi-Fi, батарея) выглядят мельче высоких (буфер, колокольчик). Здесь
    большая сторона рисунка (без пера) приводится к SIZE, а у вытянутых —
    немного больше; рисунок ставится в центр. Перо после этого прежнее.
    """
    x0 = min(g.bounds[0] for g, _ in shapes)
    y0 = min(g.bounds[1] for g, _ in shapes)
    x1 = max(g.bounds[2] for g, _ in shapes)
    y1 = max(g.bounds[3] for g, _ in shapes)
    big, small = max(x1 - x0, y1 - y0), min(x1 - x0, y1 - y0)
    if big < 4 or big / max(small, 1e-3) > 3:
        k = SIZE / 18  # точки и линии (минус, «…»): просто как все
    else:
        k = SIZE * min(big / small, 2) ** 0.15 / big
        k = min(k, MAX_SIZE / big, 1)  # мелкие (стрелки, буквы) не раздуваем
    return k, 12 - k * (x0 + x1) / 2, 12 - k * (y0 + y1) / 2


def family(t):
    """Значок, по которому выравниваются уровни (wifi-0…wifi, volume-1…)."""
    for rx, ref in FAMILIES:
        if re.fullmatch(rx, t):
            return ref
    return t


def convert(root, mirror=False, ref=None) -> str:
    """Иконка Tabler (линии) -> один залитый путь с классом ColorScheme-Text.

    ref — корень значка, по которому считать размер и положение (для семейств).
    """
    shapes = raw_shapes(root)
    k, dx, dy = fit(raw_shapes(ref) if ref is not None else shapes)
    acc = None
    for g, filled in shapes:
        g = g.transform(k, 0, 0, k, dx, dy)
        if filled:
            g = pathops.simplify(g)
        else:
            g.stroke(STROKE, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
            g.convertConicsToQuads()
            g = pathops.simplify(g)
        acc = g if acc is None else pathops.op(acc, g, pathops.PathOp.UNION)
    if mirror:
        acc = acc.transform(-1, 0, 0, 1, 24, 0)
    rule = ' fill-rule="evenodd"' if acc.fillType == pathops.FillType.EVEN_ODD else ""
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24">\n'
            f' <style id="current-color-scheme" type="text/css">.ColorScheme-Text {{ color:{COLOR}; }}</style>\n'
            f' <path class="ColorScheme-Text" fill="currentColor"{rule} d="{fmt_d(acc)}"/>\n</svg>\n')


# ---------------------------------------------------------------- Papirus
MONO_DIR = re.compile(r"/(panel|symbolic)$|^(16|18|22|24)x\d+(@2x)?/actions$")
# Цветные каталоги. 32/48 status не в счёт: там крупные цветные варианты
# значков панели (батарея, сеть), а в трее нужны тонкие.
COLOR_DIR = re.compile(r"/(apps|categories|devices|places|mimetypes|emblems|emotes)$|"
                       r"^(16|18|22|24)x\d+(@2x)?/status$|^(32|48)x\d+(@2x)?/actions$")


# То же для breeze-dark (каталоги <контекст>/<размер>): имена Plasma,
# которых нет в Papirus (brightness-high, night-light…)
BREEZE_MONO = re.compile(r"^(actions|status|devices|places|preferences|applets)/(16|22|24)(@\dx)?$")
BREEZE_COLOR = re.compile(r"^(apps|categories|mimetypes|emblems|emotes)/|/(32|48|64|96|128|256)(@\dx)?$")


def breeze_names(breeze: Path):
    """{имя: монохромное ли оно в breeze}."""
    mono: set[str] = set()
    color: set[str] = set()
    allnames: set[str] = set()
    for d in breeze.glob("*/*"):
        if not d.is_dir():
            continue
        rel = str(d.relative_to(breeze))
        names = {f.stem for f in d.iterdir() if f.suffix == ".svg"}
        allnames |= names
        if BREEZE_MONO.search(rel):
            mono |= names
        elif BREEZE_COLOR.search(rel):
            color |= names
    return {n: (n in mono and n not in color) for n in allnames}


def papirus_names(papirus: Path):
    """{имя: монохромное ли оно в Papirus (есть в панели/действиях и нигде нет цветным)}."""
    mono: set[str] = set()
    color: set[str] = set()
    allnames: set[str] = set()
    for d in papirus.glob("*/*"):
        if not d.is_dir():
            continue
        rel = str(d.relative_to(papirus))
        names = {f.stem for f in d.iterdir() if f.suffix == ".svg"}
        allnames |= names
        if MONO_DIR.search(rel):
            mono |= names
        elif COLOR_DIR.search(rel):
            color |= names
    return {n: (n in mono and n not in color) for n in allnames}


# ----------------------------------------------------------------- генерация
def generate(out: Path, papirus: Path, colored: set[str], breeze: Path | None = None) -> set[str]:
    """Пишет иконки в out (одна копия на рисунок, остальные — ссылки).

    colored — имена, которые в теме уже есть цветными (их без суффикса
    не трогаем). Возвращает множество записанных имён.
    """
    out.mkdir(parents=True, exist_ok=True)
    names = papirus_names(papirus)
    if breeze is not None and breeze.is_dir():
        for n, mono in breeze_names(breeze).items():
            names.setdefault(n, mono)  # Papirus важнее
    plan: dict[str, tuple[str, bool]] = {}  # имя -> (иконка Tabler, зеркалить)
    for name, mono in names.items():
        t, rtl = target(name)
        if not t:
            continue
        if name.endswith("-symbolic") or name.endswith("-rtl"):
            plan[name] = (t, rtl)
            continue
        # имя без суффикса: всегда добавляем его -symbolic, а само имя —
        # только если в Papirus оно монохромное и в теме нет цветного
        plan.setdefault(name + "-symbolic", (t, rtl))
        if mono and name not in colored:
            plan[name] = (t, rtl)
    written: dict[tuple[str, bool], str] = {}
    missing = set()
    for name, (t, rtl) in sorted(plan.items()):
        root = source(t)
        if root is None:
            missing.add(t)
            continue
        key = (t, rtl)
        if key in written:
            (out / f"{name}.svg").symlink_to(f"{written[key]}.svg")
        else:
            ref = family(t)
            ref_root = source(ref) if ref != t else None
            (out / f"{name}.svg").write_text(convert(root, rtl, ref_root), encoding="utf-8")
            written[key] = name
    if missing:
        print("symbolic: нет иконок Tabler (запустите --vendor):", " ".join(sorted(missing)))
    return {n for n, (t, _) in plan.items() if t not in missing}


def used_targets():
    return sorted({t for _, t in RULES} - set(EXTRA))


def vendor(outline: Path):
    """Копирует в custom/tabler только используемые иконки Tabler."""
    TABLER.mkdir(exist_ok=True)
    missing = []
    for t in used_targets():
        src = outline / f"{t}.svg"
        if src.exists():
            shutil.copy(src, TABLER / src.name)
        else:
            missing.append(t)
    lic = outline.parent.parent / "LICENSE"
    if lic.exists():
        shutil.copy(lic, TABLER / "LICENSE")
    print(f"Скопировано {len(used_targets()) - len(missing)} иконок в {TABLER}")
    if missing:
        print("Нет в Tabler:", " ".join(missing))


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--vendor":
        vendor(Path(sys.argv[2]))
    else:
        print(__doc__)
