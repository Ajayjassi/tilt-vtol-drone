#!/bin/bash
# go.sh stage... : run stages side by side, print a short tail of each log
cd "$(dirname "$0")" || exit 1
mkdir -p ../log
for k in "$@"; do
  timeout 400 python3 build.py "$k" > ../log/$k.txt 2>&1 &
done
wait
for k in "$@"; do
  echo "--- $k"
  grep -v "^    \|shapes.py\|^  [~^]" ../log/$k.txt | tail -8 | cut -c1-900
done
