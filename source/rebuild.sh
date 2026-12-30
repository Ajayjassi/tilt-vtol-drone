#!/bin/bash
# bash rebuild.sh stage...   rebuild stages, merge, mesh, then run every check
cd "$(dirname "$0")" || exit 1
bash go.sh "$@"
python3 build.py merge > ../log/merge.txt 2>&1 || exit 1
tail -5 ../log/merge.txt
python3 mesh_out.py > ../log/mesh.txt 2>&1 || exit 1
bash checkall.sh
