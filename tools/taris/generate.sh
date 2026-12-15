#!/bin/sh
# Build the Taris preview areas and their procedural surface maps offline.
set -eu
umask 077
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
cd "$here/../.."
mkdir -p target/taris
out=$(mktemp -d "$PWD/target/taris/build.XXXXXXXX")
printf 'Generating in %s\n' "$out"
cd "$out"
mkdir pack
python3 -B "$here/plaza.py"
python3 -B "$here/haven.py"
rustc --edition 2024 -O "$here/material.rs" -o ./material
./material maps
printf 'Geometry in %s/pack\nSurface maps in %s/maps\n' "$out" "$out"
