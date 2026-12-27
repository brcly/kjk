#!/bin/sh
# Says which rooms of an area the game really draws from a mod, and which files it left out and why.
#   loaded.sh <profile.toml> <module>
# `kjk module` loads the rooms before its log starts, so only `kjk play` can tell. KJK_EXE names another build of the game.
[ $# -eq 2 ] || { sed -n '2,4p' "$0"; exit 2; }
root=$(cd "$(dirname "$0")/../.." && pwd)
profile=$(realpath "$1") && log=$(mktemp) && saves=$(mktemp -d) || exit 1
KJK_SAVES=$saves "${KJK_EXE:-$root/target/release/kjk}" "--profile=$profile" play --stage "$2" --walk --headless --mute --no-splash \
  --size 640x360 --lighting "${LIGHTING:-baked}" --cmds "wait world; wait 30f; quit" > "$log" 2>&1
status=$?
grep -E 'replacement|the bake in|shared model|surface file|panic|ERROR|WARN.*(mod|room|bake)' "$log" | cut -d' ' -f3- | cut -c1-400 | sort -u
drawn=$(grep -c 'replacement: the room .* draws' "$log")
echo "$drawn rooms drawn from the mod"
rm -f "$log"; rm -rf "${saves:?}"
[ "$status" -eq 0 ] && [ "$drawn" -gt 0 ]
