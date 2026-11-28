#!/usr/bin/env bash
# Сборка движка Chocolate Doom в WebAssembly (нужен nix либо emcc в PATH).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
if ! command -v emcc >/dev/null; then
  exec nix shell nixpkgs#emscripten nixpkgs#python3 --command "$0" "$@"
fi
export EM_CACHE="${EM_CACHE:-$HOME/.cache/emscripten-holos}"
mkdir -p "$EM_CACHE"
"$ROOT/tools/ports.sh" "$EM_CACHE"
E="$ROOT/engine"
OUT="$ROOT/build/engine"
mkdir -p "$OUT"

SRC_COMMON="i_main.c i_system.c m_argv.c m_misc.c aes_prng.c d_event.c d_iwad.c d_loop.c d_mode.c deh_str.c
 gusconf.c i_cdmus.c i_endoom.c i_glob.c i_input.c i_joystick.c i_midipipe.c i_musicpack.c i_oplmusic.c
 i_pcsound.c i_sdlmusic.c i_sdlsound.c i_sound.c i_timer.c i_video.c i_videohr.c midifile.c mus2mid.c
 m_bbox.c m_cheat.c m_config.c m_controls.c m_fixed.c net_client.c net_common.c net_dedicated.c net_gui.c
 net_io.c net_loop.c net_websockets.c net_packet.c net_petname.c net_query.c net_server.c net_structrw.c
 sha1.c memio.c tables.c v_diskicon.c v_video.c w_checksum.c w_main.c w_wad.c w_file.c w_file_stdc.c
 w_file_posix.c w_merge.c z_zone.c deh_io.c deh_main.c deh_mapping.c deh_text.c"
FILES=""
for f in $SRC_COMMON; do FILES="$FILES $E/src/$f"; done
FILES="$FILES $(ls $E/src/doom/*.c) $(ls $E/textscreen/*.c) $E/opl/opl.c $E/opl/opl_queue.c $E/opl/opl_sdl.c $E/opl/opl_timer.c $E/opl/opl3.c $E/pcsound/pcsound.c $E/pcsound/pcsound_sdl.c"

PORTS="-sUSE_SDL=2 -sUSE_SDL_MIXER=2 -sUSE_SDL_NET=2"
CFLAGS="-O3 -I$E -I$E/src -I$E/src/doom -I$E/textscreen -I$E/opl -I$E/pcsound $PORTS -Wno-everything"

# самый свежий заголовок: изменился любой .h — пересобрать всё (иначе структуры
# в разных объектниках расходятся, как было с mobj_t)
NEWEST_H="$(ls -t $(find "$E/src" "$E/textscreen" "$E/opl" "$E/pcsound" -name '*.h') "$E/config.h" | head -1)"

OBJS=""
pids=()
fail=
for f in $FILES; do
  o="$OUT/$(echo "${f#$E/}" | tr '/' '_').o"
  OBJS="$OBJS $o"
  if [ ! -f "$o" ] || [ "$f" -nt "$o" ] || [ "$NEWEST_H" -nt "$o" ]; then
    emcc $CFLAGS -c "$f" -o "$o" || { rm -f "$o"; exit 1; } &
    pids+=($!)
    if [ ${#pids[@]} -ge 16 ]; then wait "${pids[0]}" || fail=1; pids=("${pids[@]:1}"); fi
  fi
done
for p in "${pids[@]}"; do wait "$p" || fail=1; done
[ -z "${fail:-}" ] || { echo "Ошибка компиляции" >&2; exit 1; }

emcc $OBJS -o "$OUT/holos-doom.js" $PORTS -O3 \
  -sWASM=1 -sALLOW_MEMORY_GROWTH=1 -sINITIAL_MEMORY=64MB -sSTACK_SIZE=4MB -sFORCE_FILESYSTEM=1 \
  -sEXPORTED_RUNTIME_METHODS=FS,callMain,ccall -sEXIT_RUNTIME=1 \
  -sERROR_ON_UNDEFINED_SYMBOLS=0 \
  -sINVOKE_RUN=0 -sENVIRONMENT=web '-sDEFAULT_LIBRARY_FUNCS_TO_INCLUDE=$UTF8ToString' -lwebsocket.js -lidbfs.js

mkdir -p "$ROOT/docs"
cp "$OUT/holos-doom.js" "$OUT/holos-doom.wasm" "$ROOT/docs/"
python3 "$ROOT/tools/stamp.py"
echo "Движок собран: docs/holos-doom.{js,wasm}"
