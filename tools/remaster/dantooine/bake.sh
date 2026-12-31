#!/bin/bash
# Bakes the split light of one outdoor area, with the soft light of its sky file and the sun and moon of its day (day.py).
#   bake.sh <game program> <profile.toml> <mod folder> <module> <work folder> [more options of detail-bake, such as --draft]
# The light comes in parts. The game draws the sun itself and adds the baked parts to it.
[ $# -ge 5 ] || { sed -n '2,4p' "$0"; exit 2; }
exe=$(realpath "$1") profile=$(realpath "$2") mod=$(realpath "$3") module=$4; mkdir -p "$5" || exit 1; work=$(realpath "$5"); shift 5
root=$(cd "$(dirname "$0")/../../.." && pwd); cd "$work" || exit 1
export KJK_MUTE=1 KJK_SAVES=$work/saves KJK_SETTINGS=$work/settings.json; cp "$root/tools/light-kinds/enhanced.json" settings.json || exit 1
python3 - "$mod/sky/$module.toml" > sun.txt <<'P' || exit 1
import sys, tomllib
sky = tomllib.load(open(sys.argv[1], 'rb')); suns = sky['sun']
numbers = suns[0]['toward'] + suns[0]['colour'] + sky['soft_light'] + (suns[1]['toward'] + suns[1]['colour'] if len(suns) > 1 else []) + [sky.get('shadow_width', .012)]
print(*numbers); print(*sky.get('replaces', []))
P
python3 -B "$root/tools/remaster/dantooine/day.py" "$mod/sky/$module.toml" day.toml || exit 1
# The game writes the area's lamps first. It can hang while it quits, so it is stopped once the file is complete.
rm -f lamps.txt; KJK_FITTED_LIGHTS=on KJK_FITTED_DUMP=$work/lamps.txt "$exe" --profile="$profile" play --stage "$module" --walk --headless --size 960x540 --cmds "wait world; wait 200f; quit" > lamps.log 2>&1 &
game=$!; while kill -0 $game 2>/dev/null; do sleep .5; grep -q 'console: done: quit' lamps.log && { sleep 3; kill -9 $game 2>/dev/null; break; }; done; wait $game 2>/dev/null
[ -s lamps.txt ] || { echo "The game wrote no lamps. See $work/lamps.log."; exit 1; }
"$exe" --profile="$profile" detail-bake "$module" --game k1 --lights lamps.txt --gpu --gpu-fields --sun "$(sed -n 1p sun.txt)" --sky-rooms "$(sed -n 2p sun.txt)" \
  --indirect-sun --day day.toml --weigh --levels "$root/${LEVELS:-data/lights/levels/$module.txt}" --placeables --placeable-light --out bake "$@" > bake.log 2>&1 || { tail -5 bake.log; exit 1; }
from=$(ls -d bake/*/b) && [ -f "$from/fingerprint.txt" ] || { echo "There is no finished bake in $work/bake."; exit 1; }
to=$mod/bakes/$module; mkdir -p "$to" && rm -rf "${to:?}" && mkdir -p "$to" && cp -r "$from"/. "$to"/ && { [ ! -d "${from%/b}/day" ] || cp -r "${from%/b}/day" "$to"/; } && rm -f "$to/probes.txt" "$to"/day/*/probes.txt
echo "$(find "$to" -type f | wc -l) files, $(du -sh "$to" | cut -f1) in $to"
