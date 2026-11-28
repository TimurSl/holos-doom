#!/usr/bin/env bash
# Конвертирует выбранные треки из music/ в docs/music/<имя_трека_Doom>.mp3
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p docs/music
conv() { # $1 — имя музыки Doom (без D_), $2 — исходный файл
  [ -f "docs/music/$1.mp3" ] && return
  ffmpeg -v error -y -i "music/$2" -vn -map_metadata -1 -ac 2 -ar 44100 -b:a 96k "docs/music/$1.mp3"
}
conv dm2ttl "Stacker, The Tesler — Welcome to the Sacwood.mp3"
conv dm2int "Пох.mp3"
conv read_m "Последний понедельник.mp3"
conv evil   "Я уникален.mp3"
conv runnin "shefos-update1.mp3"
conv stalks "Это Qчень Важно!.mp3"
conv countd "TE\$\$\$L1K - New Necro (cover).flac"
conv betwee "shefos-update2.mp3"
conv doom   "shefos-update5.mp3"
conv the_da "Даю в ебало.mp3"
conv shawn  "Поставил Windows 🚑.mp3"
conv ddtblu "shefos-update8.mp3"
conv in_cit "РСЛ против всех!.mp3"
conv dead   "Stacker,_The_Tesler_—_Environmentingonment_на_русском.mp3"
conv stlks2 "privet_iz_tolstogo_govna.mp3"
conv theda2 "Systemd (Original edit).mp3"
conv doom2  "БЗЫКИ 105.mp3"
echo "Музыка готова: docs/music/"
