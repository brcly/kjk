#!/bin/sh
# Bakes the light of one area with a remaster mod in it, and puts the bake into the mod.
#   bake.sh <profile.toml> <mod folder> <module> [<game>]
# The profile must load the mod. <game> is k1 (default) or tsl. KJK_EXE names another build of the game.
[ $# -ge 3 ] && [ $# -le 4 ] || { sed -n '2,4p' "$0"; exit 2; }
root=$(cd "$(dirname "$0")/../.." && pwd)
KJK_PROFILE=$(realpath "$1") && mod=$(realpath "$2") || exit 1
export KJK_PROFILE
label=remaster
from=$root/target/light-kinds/game/bake-$3/bake/$label
"$root/tools/light-kinds/bake.sh" "$3" "${4:-k1}" "$label" || exit 1
set -- "$from"/*/b "$mod/bakes/$3"
[ $# -eq 2 ] && [ -f "$1/fingerprint.txt" ] || { echo "no single finished bake under $from"; exit 1; }
mkdir -p "$2" || exit 1
# probes.txt is a note of the bake that a mod may not hold.
for file in "$1"/*; do
  [ "$(basename "$file")" = probes.txt ] || cp "$file" "$2/" || exit 1
done
echo "$(ls "$2" | wc -l) files in $2"
