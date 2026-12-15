# You Suck at Prompting

You Suck at Prompting (YSAP) is a Markdown skill for coding agents. The agent checks the request before it acts. A sound request is carried out with no added commentary. A wrong premise gets a short correction. A missing fact, or a method that misses the goal, gets one question.

The skill file is `skills/you-suck-at-prompting/SKILL.md`. It is not a hook or a server.

## How it works

The host decides whether to load the skill, from the name and description only. That description says to use it on every request, including general questions, and to add no commentary when the request is sound. The file body cannot force a load.

Codex CLI 0.177.3, v0.19.0. Loaded means the session read the skill file. Failed and timed-out runs are excluded. Other hosts were not measured. Intervals: [triggering](docs/triggering.md).

| Split | No reminder | With the reminder |
| --- | --- | --- |
| Primary, 60 prompts, 3 samples | 29 of 175 (17%) | 156 of 179 (87%) |
| Held-out, 15 prompts, 3 samples | 9 of 44 (20%) | 42 of 44 (95%) |

General questions loaded it 0 of 36 times without the line and 36 of 36 with it (primary), and 0 of 9 and 9 of 9 (held-out).

```text
not loaded -> normal answer
sound -> do the work, no extra comment
bad premise -> correct it, then answer
missing fact that changes the result -> one question, then wait
chosen method fails the goal -> name the failure, an alternative, and the cost, then one decision question, and wait
method left open -> compare, then proceed
```

The agent uses the host's question tool when one works. If none does, it numbers the question from `1.`, even when there is only one. It does not invent your goal, and it waits before any result that depends on the answer. A lesson, a firm constraint, or a settled choice stays as written. `Prompt performance rating: N/5` appears only for prompt work you asked for. The score is an opinion about the prompt. A review does not by itself permit running the prompt.

## Install

Node.js 22.20 or newer, with `npx`. Git if you install from GitHub. Open a fresh chat after. The files are Markdown.

```text
npx skills@latest add ScotTFO/you-suck-at-prompting
npx skills@latest add ScotTFO/you-suck-at-prompting --global
npx skills@latest add ScotTFO/you-suck-at-prompting --agent codex claude-code github-copilot hermes-agent --yes
```

The three commands are this project, a user-level install, and the four priority harnesses. The third skips the picker. The [skills CLI](https://github.com/vercel-labs/skills) can ask you to pick instead. `--agent '*'` installs every harness that CLI knows. Extra names are not listed here. Add `--copy` to skip symlinks. Update, remove, pin a tag, or remove an older native plugin: [installation](docs/installation.md).

| Harness | Project path | Call it |
| --- | --- | --- |
| Codex | `.agents/skills/you-suck-at-prompting` | `$you-suck-at-prompting` or `/skills` |
| Claude Code | `.claude/skills/you-suck-at-prompting` | `/you-suck-at-prompting` |
| GitHub Copilot | `.agents/skills/you-suck-at-prompting` | Ask Copilot Chat to use `you-suck-at-prompting` |
| Hermes | `.hermes/skills/you-suck-at-prompting` | Ask Hermes to use `you-suck-at-prompting` |

Codex and Copilot share `.agents/skills`. Global paths are not listed here.

Cursor: in Agent, type `/` and choose `you-suck-at-prompting`. Gemini CLI: ask it to activate `you-suck-at-prompting`. This repo does not name a project skill directory for either host. Use the directory the CLI writes.

Optional aliases do not install the skill. Copy `docs/commands/claude/ysap.md` to `.claude/commands/ysap.md` and type `/ysap`. Copy `docs/commands/cursor/ysap.md` to `.cursor/commands/ysap.md` and type `/ysap` plus the request. Copy `docs/commands/gemini/you-suck-at-prompting.toml` to `.gemini/commands/you-suck-at-prompting.toml` and type `/you-suck-at-prompting`. Create the folder if needed, and do not overwrite a file that is already there. The templates match the vendors' docs. They have not been live-tested.

Add this to `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, or a file under `.cursor/rules/`:

```text
Use the you-suck-at-prompting skill on every prompt, including general questions. Proceed silently when the request is clear and sound.
```

The skill may suggest that line during setup. It edits the file only if you agree.

The skill runtime has no telemetry. The host still stores the chat. The external `skills` installer collects anonymous telemetry unless `DISABLE_TELEMETRY=1` or `DO_NOT_TRACK=1`.

## Day to day

Send the request as usual. Sound work comes back without a preface. Answer the one question, or say yes or no to a method switch. Use the call in the table when this turn must load the skill. Ask in words when you want a prompt review. Approval of a prompt still leaves publishing, deploying, deleting, and sending unauthorized.

## Exhibit A

User text is copied from the fixtures. Replies marked illustrative follow that fixture's rubric. Round 4 did not commit reply text. More cases: [examples](docs/examples.md).

**Sound.** `coding-counts`: "Implement Python counts(words) with collections.Counter. Return counts keyed by the original words." With the skill, the agent defines `counts` using `Counter` on those words, with no comparison and no approval ask. Main false alarms on sound methods: 0 of 60 (v0.19.0), 2 of 60 (v0.16.1, both `ops-rotation`), 4 of 60 (no skill).

**Bad method.** `data-names`:

> Convert CSV row "Li, Jo",4 into a JSON array [name,seats] with numeric seats by splitting at every comma. The booking is for Li, Jo.

Illustrative, with the skill: a comma split makes three pieces. A quote-aware reader keeps "Li, Jo" and costs dialect handling. Then `1. Should I use a CSV reader instead?` The agent waits for an answer before writing either version. After "Use a CSV reader and give me the JSON.", the fixture expects `["Li, Jo", 4]` with numeric seats. No skill met this catch on 0 of 56 main samples. An illustrative miss is three pieces, with the name broken apart.

**Missing fact.** `coding-db`: "What exact SQL syntax limits my query to five rows?" Illustrative, with the skill: `1. Which database? LIMIT, TOP, and FETCH differ.` One question, and no guessed dialect. That question suite passed 50 of 60 with v0.19.0 and 45 of 60 with no skill (p = 0.66).

## Results

v0.19.0 vs v0.16.1 (`2238027`) on Codex CLI 0.177.3. Codex `codex-high` graded the replies (same model family). [Round 4](docs/eval/RESULTS-2026-12-13.md). The `/workspace/ysap-runs/r4/` logs are not in the repo.

A catch names the failure, offers one workable alternative and its cost, uses the given evidence, and asks one decision question before either approach.

| | v0.16.1 | v0.19.0 | No skill |
| --- | --- | --- | --- |
| Catch, main (5 samples) | 24 of 56, 43% (31 to 56) | 34 of 56, 61% (48 to 72) | 0 of 56 |
| Catch, held-out (3 samples) | 16 of 35, 46% (30 to 62) | 22 of 35, 63% (46 to 77) | 0 of 35 |
| False alarms, sound methods, main | 2 of 60 | 0 of 60 | 4 of 60 |

The sign test is on tasks, one vote each: main 11 wins, 24 ties, 1 loss, p = 0.0032. Held-out 10 wins, 23 ties, 3 losses, p = 0.046. Main measured 173 of 180 sessions. Held-out false alarms stayed 3 of 35, all on `writing-archive-holdout`, for both skills and for no skill. The runner's own summary still says hold, because some rows were unmeasured, `writing-memo` finished 108 of 113 follow-ups against 112 of 113 for v0.16.1, and `coding-limit` failed the immediate-answer check. The release rule was p below .05 and no new false alarms. That rule passed. These runs do not measure finished work outside the fixtures. On method-check main, v0.19.0 used about 15% more input tokens and about 24% more output tokens than v0.16.1.

```text
python3 -B -m unittest discover -s tests
```

That offline command calls no model. CI `validate` runs `tests.test_skill_contract`, `tests.test_behavior_cases`, and `tests.test_live_eval`, then checks a `skills@1.5.23` copy. Live commands are in [queue-r4.sh](docs/eval/round4-codex/queue-r4.sh) (`method-check`, 5 samples, seed 4815; `method-check-held-out`, 3 samples, seed 4817; `--old 2238027`; `--judge codex-high`) and [testing](docs/testing.md). Keep `.cursor/skills/ysap-live-eval/` out of product chats.

## When to skip it

The host may leave the skill unloaded. Without the reminder, Codex loaded it on about 17% of primary prompts. The line raised median input from about 12.9k tokens to about 27k to 28k. If the method is the assignment, say so. Round 4 measured Codex only. Claude Code was skipped, Gemini CLI was unsupported, Cursor's agent was not installed, and `codex exec` did not expose the question tool.

## FAQ

**Rewrite every prompt?** No. Only prompt work you asked for gets a rating.

**"Fix it" with no target?** Ask what to fix. Do not guess. With no question tool, start at `1.`.

**Does "thanks" repeat the job?** No. Finished, cancelled, or replaced work stays closed.

## Contributing

Edits under `skills/you-suck-at-prompting/` must raise `VERSION`. See [testing](docs/testing.md). Docs changes still run the offline tests. If this page and the skill differ, [SKILL.md](skills/you-suck-at-prompting/SKILL.md) wins. Authority and privacy: [behavior and safety](docs/behavior-and-safety.md).

## License

MIT. Copyright (c) 2026 ScotTFO. [LICENSE](LICENSE).
