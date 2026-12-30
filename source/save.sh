#!/bin/bash
# copy source and check logs to the folder given, then compare
D=$(realpath -m "${1:?usage: save.sh FOLDER}")
cd "$(dirname "$0")" || exit 1
mkdir -p $D/source $D/checks
cp ./*.py ./*.sh $D/source/
cp ../log/{still,move,control,merge}.txt $D/checks/
sleep 10
diff -rq --exclude=__pycache__ ./ $D/source/ && echo "source saved and identical"
ls -l $D $D/checks
