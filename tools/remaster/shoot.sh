#!/bin/sh
# Takes pictures of an area without a window, and prints the folder that holds them.
#   shoot.sh <module> <profile.toml|original> "<x> <y> <z> <direction> <tilt> <width>"...
# It cannot say whether the game took the mod's rooms. `loaded.sh` says that.
# LIGHTING is enhanced (default), baked or classic. SIZE is 1920x1080 when left out. GAME is k1 (default) or tsl.
# KJK_PREVIEW_RT=off takes them without ray tracing. KJK_EXE names another build of the game.
[ $# -ge 3 ] || { sed -n '2,6p' "$0"; exit 2; }
root=$(cd "$(dirname "$0")/../.." && pwd)
module=$1 profile=
[ "$2" = original ] || profile="--profile=$(realpath "$2")" || exit 1
shift 2
cmds="wait 200f; " n=0
for camera; do
  cmds="${cmds}camera $camera; wait 70f; screenshot view$n; wait 4f; "
  n=$((n + 1))
done
KJK_LIGHTING=${LIGHTING:-enhanced}
KJK_PREVIEW_RT=${KJK_PREVIEW_RT:-full}
export KJK_LIGHTING KJK_PREVIEW_RT
log=$(mktemp) || exit 1
python3 -B "$root/tools/remaster/preview.py" "${KJK_EXE:-$root/target/release/kjk}" $profile module "${GAME:-k1}" "$module" \
  --lighting "$KJK_LIGHTING" --headless --mute --size "${SIZE:-1920x1080}" --cmds "${cmds}quit" > "$log" 2>&1
status=$?
run=$(grep -oE 'kjk-artifacts/runs/[0-9-]+' "$log" | head -1)
grep -iE 'panic|failed to compile' "$log" | cut -c1-300
rm -f "$log"
found=$(ls "$run"/view*.png 2>/dev/null | wc -l)
echo "$found of $n pictures in $PWD/$run"
[ "$status" -eq 0 ] && [ "$found" -eq "$n" ]
