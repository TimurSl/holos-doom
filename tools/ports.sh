#!/usr/bin/env bash
# Готовит порты SDL2 для emscripten через git clone (если скачивание
# архивов с github.com недоступно). Использование: tools/ports.sh <EM_CACHE>
set -euo pipefail
CACHE="$1"
port() { # $1 — имя порта, $2 — репозиторий, $3 — тег, $4 — каталог внутри архива
  local dir="$CACHE/ports/$1" url="https://github.com/$2/archive/$3.zip"
  [ -f "$dir/.emscripten_url" ] && [ "$(cat "$dir/.emscripten_url")" = "$url" ] && return
  rm -rf "$dir" && mkdir -p "$dir"
  git clone -q -c advice.detachedHead=false --depth 1 --branch "$3" "https://github.com/$2" "$dir/$4"
  echo "$url" > "$dir/.emscripten_url"
}
port sdl2       libsdl-org/SDL           release-2.32.10 SDL-release-2.32.10
port sdl2_mixer libsdl-org/SDL_mixer     release-2.8.0   SDL_mixer-release-2.8.0
port sdl2_net   emscripten-ports/SDL2_net version_2      SDL2_net-version_2
