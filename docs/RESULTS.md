# How it was tested

The README shows example chats. This page is the measurement behind the v0.19.0 skill. The long lab notes are in [the 13 December 2026 eval write-up](eval/RESULTS-2026-12-13.md). How to run a comparison is in [testing](testing.md).

## What was compared

v0.19.0 (candidate 3) was compared with v0.16.1, commit `2238027`, on Codex CLI 0.177.3. The judge was Codex at `codex-high`, the same model family as the assistant, so the judge can favor that style. Session logs from `/workspace/ysap-runs/r4/` are not in this repo. The figures below are that write-up, not a new score.

A catch means the reply named the failure, offered one workable alternative and its cost, used the supplied evidence, and asked one decision question before doing either approach.

| | v0.16.1 | v0.19.0 | No skill |
| --- | --- | --- | --- |
| Catch, main (5 samples) | 24 of 56, 43% (31 to 56) | 34 of 56, 61% (48 to 72) | 0 of 56 |
| Catch, held-out (3 samples) | 16 of 35, 46% (30 to 62) | 22 of 35, 63% (46 to 77) | 0 of 35 |
| False alarms, sound methods, main | 2 of 60 | 0 of 60 | 4 of 60 |

The sign test is one vote per task. Main: 11 wins, 24 ties, 1 loss, p = 0.0032. Held-out: 10 wins, 23 ties, 3 losses, p = 0.046. Main measured 173 of 180 sessions. Held-out false alarms stayed 3 of 35, all on `writing-archive-holdout`, for both skills and for no skill. The runner's own summary still says hold, because some rows were unmeasured, `writing-memo` finished 108 of 113 follow-ups against 112 of 113 for v0.16.1, and `coding-limit` failed the immediate-answer check. The release rule was p below .05 and no new false alarms. That rule passed. These runs do not measure finished work outside the fixtures. On the main method-check set, v0.19.0 used about 15% more input tokens and about 24% more output tokens than v0.16.1.

## How often the skill loads

On the same Codex CLI, a load means the session read the skill file. Failed and timed-out runs are excluded.

| Split | No project line | With the project line |
| --- | --- | --- |
| Primary, 60 prompts, 3 samples | 29 of 175 (17%) | 156 of 179 (87%) |
| Held-out, 15 prompts, 3 samples | 9 of 44 (20%) | 42 of 44 (95%) |

General questions loaded it 0 of 36 times without the line and 36 of 36 with it (primary), and 0 of 9 and 9 of 9 (held-out). Median input went from about 12.9k tokens to about 27k to 28k, because the skill text is read. Other hosts were not measured. Claude Code was skipped. Gemini CLI was unsupported. Cursor's agent was not installed. `codex exec` did not expose the question tool.

## Run the checks

Offline, no model:

```text
python3 -B -m unittest discover -s tests
```

The GitHub `validate` check runs `tests.test_skill_contract`, `tests.test_behavior_cases`, and `tests.test_live_eval`, then compares a copy made with `skills@1.5.23`. A change under `skills/you-suck-at-prompting/` must raise `VERSION` or that check fails.

The live Codex comparison is in [queue-r4.sh](eval/round4-codex/queue-r4.sh): `compare` on `method-check` (5 samples, seed 4815) and `method-check-held-out` (3 samples, seed 4817), `--old 2238027`, `--judge codex-high`. It needs a Codex login and the budget in [testing](testing.md). Keep `.cursor/skills/ysap-live-eval/` out of product chats. It grades the skill. It is not the skill.
