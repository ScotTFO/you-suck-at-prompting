#!/usr/bin/env bash
# Codex-only remainder: Codex host, Codex high judge, Codex default agreement judge. No Claude calls.
cd /workspace/ysap-run
R=.cursor/skills/ysap-live-eval/scripts/ysap_live_eval.py
OLD=2238027; NEW=codex-candidate-1-held
O=/workspace/ysap-runs
run() { name=$1; shift; if [ -f $O/$name.done ]; then return; fi; echo "$(date) START $name" >> $O/queue.log; python3 -B $R "$@" --run-dir $O/$name --long-run --budget 90000 > $O/$name.log 2>&1; echo "$(date) END $name rc=$?" >> $O/queue.log; touch $O/$name.done; }
CMPC="compare --old $OLD --new $NEW --jobs 4 --timeout 300 --host codex --judge codex-high --agreement-judge codex --model-family openai --judge-family openai"
run mch-codex3 $CMPC --suite method-check-held-out --samples 3 --seed 4817
run gqh-codex3 $CMPC --suite general-question-held-out --samples 3 --seed 4818
echo "$(date) CODEX QUEUE DONE" >> $O/queue.log
