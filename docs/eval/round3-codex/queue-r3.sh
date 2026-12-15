#!/usr/bin/env bash
# Round 3: candidate 2 vs current vs no skill. Codex host, codex-high judge, codex default agreement judge. No Claude.
cd /workspace/ysap-run
R=.cursor/skills/ysap-live-eval/scripts/ysap_live_eval.py
OLD=2238027; NEW=codex-candidate-2
O=/workspace/ysap-runs/r3
mkdir -p $O
run() { name=$1; shift; if [ -f $O/$name.done ]; then return; fi; echo "$(date) START $name" >> $O/queue.log; python3 -B $R "$@" --run-dir $O/$name --long-run --budget 90000 > $O/$name.log 2>&1; echo "$(date) END $name rc=$?" >> $O/queue.log; touch $O/$name.done; }
CMPC="compare --old $OLD --new $NEW --jobs 4 --timeout 300 --host codex --judge codex-high --agreement-judge codex --model-family openai --judge-family openai"
run mc-c2 $CMPC --suite method-check --samples 5 --seed 4815
run mch-c2 $CMPC --suite method-check-held-out --samples 3 --seed 4817
run gq-c2 $CMPC --suite general-question --samples 5 --seed 4816
run gqh-c2 $CMPC --suite general-question-held-out --samples 3 --seed 4818
run trig-primary-c2 trigger --host codex --variant current=$OLD --variant cand2=$NEW --with-instructions-snippet --split primary --samples 3 --jobs 4 --seed 21
run trig-held-c2 trigger --host codex --variant current=$OLD --variant cand2=$NEW --with-instructions-snippet --split held-out --samples 3 --jobs 4 --seed 22
echo "$(date) R3 QUEUE DONE" >> $O/queue.log
