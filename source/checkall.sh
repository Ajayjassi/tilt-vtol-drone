#!/bin/bash
# both interference checks on the current parts, one after the other (each uses all four cores)
cd "$(dirname "$0")" || exit 1
python3 check.py still > ../log/still.txt 2>&1
python3 check.py move > ../log/move.txt 2>&1
python3 check.py control > ../log/control.txt 2>&1
grep "HIT\|hits,\|still:" ../log/still.txt
tail -12 ../log/move.txt
cat ../log/control.txt
