#!/bin/bash
# Pack the finished files and copy them to the folder given, then compare the copies.
set -euo pipefail
D=$(realpath -m "${1:?usage: deliver.sh FOLDER}")
cd "$(dirname "$0")/../out"
S=$(mktemp -d)
mkdir -p "$S" "$D"
cp dolphin_vtol.blend "$S/"
cp cad/drawings.pdf cad/parts_list.xlsx "$S/"
cp render/hero_hover.png "$S/drone_hover.png"
cp render/hero_cruise.png "$S/drone_cruise.png"
cp render/tilt_transition.png "$S/drone_tilt_unit.png"
cd cad
rm -f "$S"/*.zip
zip -q -6 -r "$S/assembly_step.zip" assembly &
zip -q -6 -r "$S/parts_step.zip" step &
zip -q -6 -r "$S/print_and_cut_files.zip" print flat &
wait
for z in "$S"/*.zip; do unzip -tq "$z"; done
cp "$S"/* "$D/"
sleep 10
for f in "$S"/*; do cmp "$f" "$D/$(basename "$f")" && echo "same $(du -h "$f" | cut -f1) $(basename "$f")"; done
