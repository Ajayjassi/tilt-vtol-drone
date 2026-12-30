#!/bin/bash
# bash shots.sh WxH SAMPLES name...   renders one after another (each uses all cores)
S=$1 N=$2
shift 2
for n in "$@"; do
  python3 blend.py shot "$n" "$S" "$N" >../log/shot_$n.txt 2>&1 || { echo "$n FAILED"; tail -3 ../log/shot_$n.txt; }
done
ls -l ../out/render/*.png
