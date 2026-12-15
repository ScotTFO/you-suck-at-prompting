#!/usr/bin/env bash
# Round 4: candidate 3 vs current vs no skill. Waits for the round 3 queue to finish. Codex only.
O=/workspace/ysap-runs/r4; mkdir -p $O
while ! grep -q 'R3 QUEUE DONE' /workspace/ysap-runs/r3/queue.log; do sleep 30; done
cd /workspace/ysap-run
R=.cursor/skills/ysap-live-eval/scripts/ysap_live_eval.py
OLD=2238027; NEW=codex-candidate-3
run() { name=$1; shift; if [ -f $O/$name.done ]; then return; fi; echo "$(date) START $name" >> $O/queue.log; python3 -B $R "$@" --run-dir $O/$name --long-run --budget 90000 > $O/$name.log 2>&1; echo "$(date) END $name rc=$?" >> $O/queue.log; touch $O/$name.done; }
CMPC="compare --old $OLD --new $NEW --jobs 4 --timeout 300 --host codex --judge codex-high --agreement-judge codex --model-family openai --judge-family openai"
run mc-c3 $CMPC --suite method-check --samples 5 --seed 4815
run mch-c3 $CMPC --suite method-check-held-out --samples 3 --seed 4817
run gq-c3 $CMPC --suite general-question --samples 5 --seed 4816
run gqh-c3 $CMPC --suite general-question-held-out --samples 3 --seed 4818
run trig-primary-c3 trigger --host codex --variant current=$OLD --variant cand3=$NEW --with-instructions-snippet --split primary --samples 3 --jobs 4 --seed 21
run trig-held-c3 trigger --host codex --variant current=$OLD --variant cand3=$NEW --with-instructions-snippet --split held-out --samples 3 --jobs 4 --seed 22
echo "$(date) R4 QUEUE DONE" >> $O/queue.log
