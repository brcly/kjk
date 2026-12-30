#!/bin/sh
# Builds all rooms of the Endar Spire as a mod and bakes their light. The ship has two areas. `end_m01aa` reaches from the crew
# quarters to the bridge and the room of the last stand. `end_m01ab` is the Starboard Section with the escape pods.
#   build.sh <folder> [nobake]
# The folder gets `original`, which is the export of the original rooms, `mod` and `profile.toml`.
# With `nobake` the old light stays, which is enough to look at a changed shape.
#
# KJK_KOTOR1 names the game folder. KJK_EXE names a build of the game, or else target/release/kjk is used.
# Python needs numpy, Pillow and meshoptimizer.
[ $# -ge 1 ] && [ $# -le 2 ] || { sed -n '2,10p' "$0"; exit 2; }
set -e
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../../.." && pwd)
mkdir -p "$1/original" "$1/mod"
out=$(realpath "$1")
export KJK_EXE="${KJK_EXE:-$root/target/release/kjk}"

for room in m01aa_01a m01aa_02a m01aa_03a m01aa_04a m01aa_10 m01aa_05a m01aa_06b m01aa_09 m01aa_06a m01aa_07a m01aa_08c m01aa_08a m01aa_08b m01aa_07b; do
  [ -f "$out/original/$room.glb" ] || "$KJK_EXE" export-room --game k1 end_m01aa "$room" --out "$out/original"
done
for room in m01ab_09a m01ab_09b m01ab_10a m01ab_11a m01ab_12a; do
  [ -f "$out/original/$room.glb" ] || "$KJK_EXE" export-room --game k1 end_m01ab "$room" --out "$out/original"
done
if [ ! -f "$out/original/dor_lhr02.glb" ]; then
  "$KJK_EXE" export-model --game k1 --module end_m01aa plc_chair2 plc_footlker dor_lhr01 dor_lhr02 plc_pwrcond --out "$out/original"
fi
cat > "$out/profile.toml" <<P
name = "endar-spire"
game = "k1"

[[layers]]
name = "endar_spire_remaster"
kind = "mod_folder"
path = "$out/mod"
enabled = true
P
python3 -B "$here/build.py" "$out/original" "$out/mod"
"$KJK_EXE" mod check "$out/mod"
[ "$2" = nobake ] && exit 0
# The fine light texture is only for these rooms. Their narrow parts would smear on the usual one.
KJK_BAKE_TEXEL=0.035 KJK_BAKE_TEXEL_ROOM=m01aa_01a,m01aa_02a,m01aa_03a,m01aa_04a,m01aa_10,m01aa_05a,m01aa_06b,m01aa_09,m01aa_06a,m01aa_07a,m01aa_08c,m01aa_08a,m01aa_08b sh "$here/../bake.sh" "$out/profile.toml" "$out/mod" end_m01aa
KJK_BAKE_TEXEL=0.035 KJK_BAKE_TEXEL_ROOM=m01ab_09a,m01ab_10a,m01ab_11a,m01ab_12a sh "$here/../bake.sh" "$out/profile.toml" "$out/mod" end_m01ab
sh "$here/../loaded.sh" "$out/profile.toml" end_m01aa
sh "$here/../loaded.sh" "$out/profile.toml" end_m01ab
