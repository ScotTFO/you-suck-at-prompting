#!/usr/bin/env bash
# usage: run.sh NAME SUITE
cd /workspace/ysap-runs/r3/score
N=$1; S=$2
RES=$(python3 -c "import json;print([f for f in json.load(open('../$N.log'))['files'] if f.endswith('.json')][0])")
MD=$(dirname $RES)/$(basename $RES .json).md
echo RES $RES
python3 -B orig_score.py $RES $S
python3 -B replay3.py ../$N $RES $S $N | sed 's/^/strict-replay: /'
python3 -B replay3.py ../$N $RES $S $N --relax | sed 's/^/relax-replay: /'
python3 -B score3.py ../$N $RES $S $N | grep -E '^(==|old|new|off|pairwise)'
grep -E 'Verdict|agreement' $MD | head -12
