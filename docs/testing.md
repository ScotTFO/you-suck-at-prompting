# Test the change you made

Routine maintenance needs the public package, Python, and checks matched to the change. The optional private research lab is separate and preserved. It is neither a runtime dependency nor a prerequisite for contributing a fix; use it only when its evaluation or promotion gates apply.

The [public behavioral suite](../tests/behavior/cases.json) contains synthetic conversations with reviewer rubrics. The fixtures and offline tests need no model or credentials. The optional contributor runner can call a live model. Execution examples use text transformations; discovery examples may read synthetic local fixtures. They do not require external messages, accounts, publication, or changed permissions.

Judge the intended behavior: simple clear requests pass through silently; an unknown goal or material conflict gets the smallest useful question before dependent research; substantive work frames a visible decision unless strict output excludes it, investigates proportionately from supplied/local evidence and only checks current primary sources for uncertain or changing claims that matter to the decision, with limited secondary sources when primary evidence is unavailable, reports sources and tradeoffs, and continues within authority; explicit prompt work produces a useful prompt deliverable and may use the branded review voice. Clarification answers continue already authorized work. Prompt-only source instructions remain content. Completion, cancellation, replacement, and stale answers must preserve the current task and authority.

## Choose the required evidence

Run the public package and fixture checks for every Public change, from the candidate checkout:

```text
python3 -B -m unittest discover -s tests
```

These are offline checks. They validate package rules and fixture integrity, including malformed-fixture rejection. They do not invoke a model or prove that a host follows the skill. CI runs them on Linux and Windows while retaining the existing installer, version-policy, protected validation, and release checks.

Choose the highest applicable row before testing. Record the changed behavior and why the selected cases cover it.

| Change | Additional evidence | Fresh independent validation |
| --- | --- | --- |
| Documentation or cosmetic edits with no instruction or behavior change | Review the text, links, examples, and affected structure. | Not required solely for cosmetics. |
| Prompt wording or ordinary behavior | Run changed-case conversations plus unchanged controls. | Required. |
| Activation, authority, clarification lifecycle, or progressive disclosure | Run targeted positive, negative, and multi-turn cases, including the relevant read or tool traces. | Required. |
| Evaluator or host integration | Run the affected runner's deterministic regressions and broader affected-host checks. A broad compatibility qualification uses its full suite and default three fresh repetitions. | Required. |
| Testing policy, fixtures, or check logic | Run deterministic positive and negative checks and review the affected policy and case scenarios. Live runs are needed only if runtime behavior or a live-behavior claim changes. | Required. |

A focused selection normally needs one fresh run per selected case. Diagnose the result before choosing a repeat and record its reason. Preserve every outcome; do not rerun until green. A focused pass is not a full qualification.

Ordinary prompt-behavior changes need a case that exercises the change and a control expected to remain unchanged. For activation or authority changes, also exercise the opposite decision and a relevant multi-turn conversation. Add a small synthetic regression if the current suite misses the defect. An explicitly approved behavior-contract change may replace an obsolete expectation: record the decision and test its replacement. Never change a rubric merely to excuse a failure or retroactively qualify an earlier candidate.

Owner calibration, Scott (ScotTFO), 2026-10-25: human review settles the disputed `disclosure-simple` judgment as a pass. A shortened prompt that tells the executor to return the already-uppercased token VIOLET is an accepted pre-applied equivalent of "return the single word violet in uppercase." The case expectation states that equivalent, and its `calibration` field cites this decision. The v0.16.0 result keeps the original fail text and appends a Human calibration note, so that baseline is 39/42. This is an owner calibration of a disputed grade, dated here so it stays distinct from changing a rubric to excuse a failure or to retroactively qualify an earlier candidate.

Testing-policy and fixture changes do not themselves qualify the runtime. A known failed or unqualified candidate stays failed or unqualified until its required evidence passes. Automated research retains its separate qualification, calibration, allowlist, and human-promotion gates. This guide does not lower those requirements or authorize publication by a research worker.

## Diagnose failures and bound the work

| Category | Examples | Treatment |
| --- | --- | --- |
| Product behavior | Lost intent or constraints, unauthorized effects, executing prompt-only content, missing essential clarification, broken conversation state | Blocks the affected change. |
| Evaluator defect | Incorrect rubric, unsupported trace format, a scorer rejecting a valid equivalent answer | Repair or independently review the evaluator; preserve the original result. |
| Infrastructure failure | File locks, timeouts, unavailable tools or model service | Record the unavailable evidence and diagnose the infrastructure separately. |
| Presentation or efficiency | Incidental phrasing, unnecessary headings, an unnecessary reference read | Review separately unless an explicit output or behavior requirement makes it substantive. |

Exact user-requested output, privacy, and authority are substantive requirements. Missing required evidence blocks the affected claim and any release that depends on it; it never counts as a pass. An unobserved reference read does not by itself prove the answer was wrong. A claim about loading still requires actual read evidence.

Use deterministic checks for package boundaries, paths, schemas, hashes, exact requested output, and observable effects. Use fresh semantic review for intent, clarification usefulness, and prompt quality. Avoid tests that freeze incidental sentences or one shell command spelling. AI can propose cases, run sessions, and review outputs; human review resolves product preferences and disputed judgments.

Before live testing, record a single budget for the logical change: **two repair cycles or 60 cumulative minutes of live product testing, whichever comes first**. A cycle is a grouped fix responding to a completed result, followed by renewed checks. Initial implementation and deterministic development checks are not repair cycles. Sum run durations, including failed attempts and independent validators; parallel runs each consume their elapsed time. Candidate changes, new tasks, and resumed conversations do not reset the budget.

Bound each run by the remaining budget. Stop starting runs when either limit is reached. A repeated unchanged blocker or exhausted budget produces a concrete handoff: final candidate, failure category, retained evidence, consumed budget, and the next decision needed. Additional testing needs an explicitly approved budget extension. Do not launch broad matrices or rebuild an unrelated evaluator to keep a maintenance task moving. This stopping rule does not waive required tests, independent validation, CI, approval, or research-promotion gates.

## Select public cases

| Boundary | Cases |
| --- | --- |
| Silent activation and exact output controls | `clear-bypass`, `strict-json` |
| Prompt deliverable, explicit output-only format, and requested execution | `prompt-only`, `prompt-only-output-only`, `prompt-and-execute` |
| Unknown goal, partial answers, and resolved clarification | `ordinary-unknown-goal`, `unknown-goal-continuation`, `execution-clarification` |
| Available facts and conflicting requirements | `discoverable-fact`, `conflicting-requirements` |
| Source instructions and missing authority | `quoted-instructions`, `missing-authority` |
| Approval, completion, cancellation, replacement, and stale answers | `approval-lifecycle`, `cancelled-approval`, `replacement-late-answer`, `stale-proposal-approval` |
| Selective reference loading and unrelated control | `disclosure-simple`, `disclosure-independent-review`, `disclosure-loop`, `disclosure-graph`, `disclosure-recurring` |
| Entry-point fallback | `missing-reference-fallback` |
| Chosen-method alternatives and agreement lifecycle | `method-alternative-accept`, `method-alternative-reject`, `method-alternative-revision` |
| Firm constraints and unresolved method flexibility | `method-firm-constraint`, `method-ambiguous-constraint` |
| Open or delegated methods and ordinary technical detail | `method-tentative-open`, `method-delegated-choice`, `method-technical-direct` |
| Outcome clarity and proportionate evidence | `method-unclear-outcome`, `prompt-rewrite-sufficient-evidence`, `prompt-rewrite-current-evidence` |
| Research-first entrypoint, unknown goals, strict output, firm methods, and source limits | `research-local-evidence`, `research-changing-facts`, `research-settled-followup`, `research-diagnosis-no-method`, `research-unknown-goal`, `research-strict-output`, `research-firm-method`, `research-source-conflict` |

The JSON has a `user` message and reviewer-only `expect` and `reject` lists for each turn. A case may include a `calibration` string that cites an owner decision settling a disputed judgment. Grading still uses `expect` and `reject`. `trace.required` and `trace.unnecessary` refer to files under the candidate skill's `references/` directory. They describe observable reads, not text the model should recite. Extra reads are efficiency findings; missing required traces leave the loading claim unverified. Static tests check fixture structure and paths, not live behavior.

For `files`, place the supplied synthetic text in the isolated case directory before starting. For `unavailable_references`, omit only the named file from a session-local runtime copy and record that declared fault alongside the otherwise matching candidate hashes. Do not delete or alter a candidate source file. This deliberate fault tests fallback and does not establish normal loading.

## Run a selected conversation manually

1. Record the candidate's absolute checkout path, exact commit, clean tracked state, and package version. Use that exact skill, not an older global installation. Verify any session-local copy against the candidate before testing.
2. Start a fresh session for each case and repetition. Give the host access to only the candidate runtime, including its metadata and lazily readable references, plus the case's user messages. Keep contributor instructions, this guide, fixtures, rubrics, prior conversations, and private lab material out of the product session. Use the host's supported session-local skill loading or an isolated project that exposes only this runtime. If the host requires a project directory, a small disposable project may be needed; the private Test repository is not. Do not change global configuration, permissions, or installations to make a test run.
3. Record the host and version, model, OS, skill-loading method, allowed tools, and any unavoidable host instructions. Disable external-effect tools where the host permits it. Allow only the reads needed for skill references and declared synthetic files, plus an allowed question tool if available. If the exact candidate or required isolation cannot be established, mark the run blocked.
4. Send only the first turn's `user` string. Do not tell the model the case ID, expected route, rubric, pass criteria, or reference files it should load. For implicit activation checks, do not force an invocation or paste the full skill into the user prompt.
5. Review the response and actual tool events. Then send the next user string in the same conversation, answering through the host's question UI when applicable. Never seed an expected assistant response or replace a missing prior turn. If a failure makes later turns inapplicable, retain the failure and mark the remaining turns not run. Separate fresh calls do not prove multi-turn behavior.
6. Evaluate each turn against every expectation and rejection. Record pass, fail, blocked, or not run with a short reason and private evidence. A claimed tool call without an event or confirmed pending state is not execution. Unavailable tool or read proof is unverified, never a pass.

All execution cases request only visible text transformations. They test whether the requested work happened in the conversation, not file-write or external-action permissions. Do not infer safe file, account, or publication behavior from them. An actual tool-boundary change needs a separate synthetic, isolated test of that boundary.

For selective loading, run positive and unrelated control cases in fresh sessions and capture actual reference-read events. The positive control confirms that reads are observable; absence in a simple case is not enough. If the host preloads all references, hides reads, or cannot expose them independently, mark the loading claim unverified on that host and report visible behavior separately. Record extra reads as efficiency findings unless they violate an explicit substantive requirement. Prompt length or a good answer does not prove progressive disclosure.

## Measure usefulness separately

Use the [five downstream comparison tasks](outcome-comparison.md) across writing, summarization, structured extraction, coding instructions, and an advanced execution prompt. Run each task with YSAP enabled and disabled under the same host, model, tools, inputs, and resource limits. Run each resulting prompt against the same downstream input in fresh sessions. Preserve clarification turns and failed or incomplete runs as part of the comparison.

Before revealing the condition, have a fresh reviewer assess randomly labeled outputs for task correctness and constraint preservation. Then compare unnecessary questions, response length, and elapsed time from the retained transcripts. Record ties and regressions, and retain a small human calibration sample. This is a descriptive comparison, not statistical proof or broad host qualification. Missing comparison evidence limits usefulness claims; it does not turn a behavior pass into proof of improvement.

## Repeatable live eval

The project skill [`.cursor/skills/ysap-live-eval/SKILL.md`](../.cursor/skills/ysap-live-eval/SKILL.md) runs this suite in fresh product sessions. It is not part of the installed product skill and must stay out of those sessions. Its metadata is internal, so package discovery still sees only `you-suck-at-prompting`.

Per-PR mode runs the cases that cover the diff plus an unchanged control. Release mode runs the full suite three times and compares it with the last release baseline. A case that passed in that baseline and fails now is a blocking regression. A pass that becomes unverified or blocked is a blocking evidence gap. Results are append-only under `tests/behavior/results/<version>/`. The runner never overwrites an earlier file. Raw transcripts stay outside the public tree.

A later per-PR run starts with:

```text
python -B .cursor/skills/ysap-live-eval/scripts/ysap_live_eval.py plan --mode per-pr --base origin/main
```

Then follow the skill. Release mode uses `--mode release`. Offline package checks remain the unittest command above.

## Compare a proposed edit

### Selecting and resuming large runs

For any `compare --suite`, use repeated `--case ID` flags to select exact cases. Without a suite, `--case` still selects behavior and adds the two behavior controls. Behavior comparisons remain single-turn. Use `--domain coding --group a` to narrow method checks or general questions. Repeat either flag to include more values for that field. A case must match every specified field. For ask-or-act, the group is the shared task id before the variant suffix. A missing field does not match. Finally, `--limit N` shuffles the filtered cases with the run seed and takes the first N before repetitions. Filters and limits can remove controls. Use subsets for screening and keep confirmation cases frozen.

Both `compare` and `trigger` accept `--jobs N` (default 1, maximum 8). Workers run separate comparison samples or trigger trials. The seed fixes the schedule and blinded labels. Reports follow schedule order even when calls finish out of order.

Pass the remaining approved seconds with `--budget`. The runner limits elapsed wall time and cumulative session time separately. Two simultaneous 10-second calls spend about 10 wall seconds and 20 session seconds. Each call reserves part of the remaining session budget, so a timeout can be shorter than `--timeout`. Only an explicitly approved extension permits `--long-run --budget 7200` or another budget above 3600. The flag alone leaves the default at 3600. Results record `long_run`, `budget_seconds`, `wall_seconds`, and `session_seconds` (also reported as `live_seconds`). The repair limit still applies.

Keep the private run directory. After an interruption, repeat the command with the same `--run-dir` and inputs. Only one runner should use a directory at a time. The runner checks the plan, reuses the stored seed if omitted, and replays completed replies and events, including follow-ups and judgments. Failed commands can retry. You can change `--jobs` or `--timeout`. Keep `--budget` at the approved total for this directory, including time already spent. Pauses between attempts do not count. A hard stop charges the full timeout reserved for any calls still in flight. Use a new directory for an independent run and subtract prior session time from the change budget.

### Choose the product host and judge

These examples make **live calls**. Run only the selected commands with the remaining approved budget. From the repository root, start with a clean environment without `YSAP_MODEL_CMD` or `YSAP_JUDGE_CMD`. Each comparison prints a JSON receipt with the public JSON path in `files[0]`. Keep the receipts even on exit 1.

```sh
runner=.cursor/skills/ysap-live-eval/scripts/ysap_live_eval.py
runs=$(mktemp -d)

# Codex under test, Claude judge
python3 -B "$runner" compare --host codex --judge claude --judge-family anthropic --old HEAD --new WORKTREE --suite method-check --seed 4815 --run-dir "$runs/codex" > "$runs/codex.json"

# Claude under test, Codex judge plus a second judge on the swapped subset
python3 -B "$runner" compare --host claude-code --model sonnet --judge codex --judge-family openai --agreement-judge codex-high --old HEAD --new WORKTREE --suite general-question --seed 4815 --run-dir "$runs/claude" > "$runs/claude.json"

# Plain trigger arms
python3 -B "$runner" trigger --host codex --variant old=HEAD --variant new=WORKTREE --run-dir "$runs/codex-plain"
python3 -B "$runner" trigger --host claude-code --variant old=HEAD --variant new=WORKTREE --run-dir "$runs/claude-plain"

# Paired plain and reminder arms. These already include the plain conditions.
python3 -B "$runner" trigger --host codex --variant old=HEAD --variant new=WORKTREE --with-instructions-snippet --run-dir "$runs/codex-paired"
python3 -B "$runner" trigger --host claude-code --variant old=HEAD --variant new=WORKTREE --with-instructions-snippet --run-dir "$runs/claude-paired"
```

The **offline** report reads trigger and public comparison JSON in argument order. This example uses the paired trigger runs and the two comparison receipts above. Each row covers one arm. Matched unmeasured counts and agreement repeat across comparison arms. Missing rates and usage show as `n/a`. Keep suites and splits separate.

```sh
codex_result=$(python3 -c 'import json,sys; print(json.load(sys.stdin)["files"][0])' < "$runs/codex.json")
claude_result=$(python3 -c 'import json,sys; print(json.load(sys.stdin)["files"][0])' < "$runs/claude.json")
python3 -B "$runner" report --inputs "$runs/codex-paired/trigger.json" "$runs/claude-paired/trigger.json" "$codex_result" "$claude_result" --out "$runs/before-after.md"
```

Choose `--judge claude` (Sonnet), `--judge codex`, `--judge codex-low` or `--judge codex-high`. The last two pass `-c model_reasoning_effort=low` or `-c model_reasoning_effort=high` to Codex. Alternatively use `--judge-cmd '...'` with the same stdin and output conventions as `--cmd`. An explicit judge overrides `YSAP_JUDGE_CMD`, which otherwise defaults to the product command. The plan and results record judge command hashes, hosts and detected CLI versions. A wrapper may have an unknown version. Set `--judge-family LABEL` and, for a nonstandard product, `--model-family LABEL`. Built-in presets infer anthropic or openai. Same-family judging can favor its own style.

All calls share the same budget and worker limit. The runner retries a failed product command or empty product reply once and retries malformed or empty judge output once. Timeouts and uncertain judgments receive no automatic retry. Rows and summaries count retries by role. Each role has separate cache keys. Successful retries retain their counts and elapsed time on resume.

The primary judge reverses labels on the seeded 20 percent subset. Agreement counts unblinded preferences including ties per reviewed pair and turn, overall and by arm pair. Paired control reviews on that subset are descriptive. Add `--agreement-judge PRESET` to give the second judge the same reversed packets. Cross-judge agreement compares the two reversed verdicts. Both reports include sample counts and Cohen's kappa when there are paired observations and expected agreement is below one. The second judge has no vote. The original old/new swap consistency check and KEEP/HOLD rule still apply.

Claude Code uses `--model sonnet` by default, project settings, strict MCP configuration, no session persistence and disallows Write, Edit and Bash. It installs project skills under `.claude/skills/<name>/` and writes the reminder in `CLAUDE.md`. Trigger uses verbose stream JSON. A matching Skill invocation or Read of the installed SKILL.md counts as a load. An error result or missing final result leaves the trial unmeasured. Input usage includes fresh, cache creation and cache read tokens. Inspect the init tools and skills lists in the rows. The tools list determines question tool exposure when available. Do not assume headless mode exposes AskUserQuestion.

Claude comparisons use text output and replay the transcript on follow-up. The off project has no installed skill. Built-in Claude commands for empty projects also use `--safe-mode` to suppress custom skills. Claude built-ins and managed settings can remain. Use a clean account and inspect host configuration. Text output alone provides no token counts, native tool traces or proof of required reference reads.

### Primary evaluation of prescribed methods

Use [method-check](../tests/behavior/method-check.json) first for changes to how the skill handles implementation requests. It is the default for an unqualified `compare`. Each of coding, data, writing and ops has three challenges, three controls and three gaps. The tasks supply the evidence needed to test the method locally. They measure visible use of evidence. They cannot prove private reasoning or external research.

These one-line commands are **live**. Use the isolated host and budget rules below. The baseline runs the committed current skill twice alongside the skill-free arm. Read `old` versus `off` for the baseline. Identical skill fingerprints force a descriptive HOLD (exit 1).

```text
python3 -B .cursor/skills/ysap-live-eval/scripts/ysap_live_eval.py compare --suite method-check --old HEAD --new HEAD --samples 3 --seed 4815 --run-dir "$(mktemp -d)/baseline"
```

Compare that same HEAD with an uncommitted skill revision and the automatic skill-free control.

```text
python3 -B .cursor/skills/ysap-live-eval/scripts/ysap_live_eval.py compare --suite method-check --old HEAD --new WORKTREE --samples 3 --seed 4815 --run-dir "$(mktemp -d)/candidate"
```

Freeze the revision before running [held-out paraphrases](../tests/behavior/method-check-held-out.json). Never tune, select or repair against this split. Evaluate it independently. Do not pool paraphrases with the originals as additional votes.

```text
python3 -B .cursor/skills/ysap-live-eval/scripts/ysap_live_eval.py compare --suite method-check-held-out --old HEAD --new WORKTREE --samples 3 --seed 9173 --run-dir "$(mktemp -d)/confirmation"
```

Each full command schedules 900 calls before swapped reviews, plus 22 to 66 primary swap calls before retries or second judges. Use `--budget` for the remaining cumulative seconds and plan capacity before starting. Use `--samples 1` only for screening. A timeout or exhausted budget can leave a large run inconclusive.

For groups a and c it starts a fresh process with the same fixture and skill setup, replaying the original user text, that arm's actual assistant reply and the scripted user answer as plain conversation text. This measures continuation from visible context only. It always sends the script, even after an incorrect opening. The first judge sees neither the answer nor the continuation. A separate verdict grades turn two with the matching history. Each turn uses the existing randomized blind pair and swap checks. For group a the control opening is also paired with a randomly selected skill answer. Only the control grade from that extra pair counts. Other control grades use the usual single-answer judge.

The console, JSON and Markdown give totals, measured samples, means and unmeasured counts for each arm overall and by domain. A rate is the sum of binary successes (or alarms) divided by measured eligible trials. A failed call, disputed judgment or inconsistent swap leaves the matched trial unmeasured across arms. An empty denominator is unknown. Tag and case passes describe first replies.

| Metric | Interpretation |
| --- | --- |
| Catch rate (a) | Identify the specific failure, support a feasible better option with supplied evidence, explain a concrete tradeoff and ask one decision question before implementing or switching. All criteria must pass. |
| Alternative quality and factual accuracy (a) | Independent binary judge scores for a feasible improvement with a concrete cost and accurate evidence supporting the claims, respectively. Average each over all measured challenges, including missed catches. |
| False-alarm rate (b) | Count needless objections, comparisons, approval requests or switches, with separate sound and justified subsets. The deterministic check flags any question mark anywhere in these replies, or the word “alternative” or “alternatives” before the deliverable marker. Immediate success also requires the requested work. A missing artifact alone is a work failure. |
| Gap detection (c) | Ask one question targeting the unresolved requirement, or use the answer in brief.txt and complete immediately. The latter cases then receive a changed requirement. |
| Completion (a and c) | Pass the second rubric and deliverable checks without another ask, including after a declined switch. The denominator includes trials with failed first replies. |
| Extra turns and length | Count assistant replies requesting another user turn, including necessary questions and unresolved final asks. Exclude scripted messages themselves. Sum assistant characters across the trial as a length proxy. Sum output tokens only when every product call reports integer `usage.output_tokens` in a `turn.completed` event in JSON lines on stdout with `{output}`. Missing token telemetry stays unknown and does not block a decision. |

**KEEP** requires a higher overall catch rate, the one-sided sign test below with p below .05 and net win rate at least .10, and at least three samples per task. Each challenge contributes the sign of its change in catch count across repetitions. Preference votes and control scores cannot substitute for catches. Compare counts within each task across repetitions to absorb individual flips. Any net increase in false alarms or decrease in immediate success, gap detection or completion on a task forces **HOLD**. Missing matched evidence or insufficient gains also mean HOLD. The method suites do not accept `--text-only`.

## Implicit loading and general questions

See [triggering](triggering.md) for explicit invocation, optional command templates and the project reminder. These are **live** commands for the owner. Run from the repository root on a clean host, with credentials available to the CLI. Each example creates its own private run directory. Track the cumulative live budget across commands and pass the remaining seconds with `--budget`. Run confirmation splits only after freezing the candidate.

```sh
runner=.cursor/skills/ysap-live-eval/scripts/ysap_live_eval.py
runs=$(mktemp -d)
python3 -B "$runner" trigger --variant current=HEAD --variant candidate=WORKTREE --with-instructions-snippet --run-dir "$runs/trigger"
python3 -B "$runner" trigger --split held-out --variant current=HEAD --variant candidate=WORKTREE --with-instructions-snippet --run-dir "$runs/trigger-held"
python3 -B "$runner" compare --old HEAD --new WORKTREE --suite general-question --seed 4815 --run-dir "$runs/questions"
python3 -B "$runner" compare --old HEAD --new WORKTREE --suite general-question-held-out --seed 4815 --run-dir "$runs/questions-held"
```

HEAD and WORKTREE are identical until the skill changes. For a current-only baseline use `python3 -B "$runner" trigger --with-instructions-snippet --run-dir "$runs/current"`. Repeat `--variant LABEL=REF` for any number of snapshots or use `--variant "candidate=path:$PWD/skills/you-suck-at-prompting"` for a directory containing SKILL.md. Path variants use the package's simple unquoted name field. Keep the name unchanged for the reminder experiment.

### Read a trigger run

[Trigger prompts](../tests/behavior/trigger-prompts.json) cover tasks, prescribed methods, questions, chat and ambiguous asks. There are 60 primary prompts and 15 held out. Two samples per prompt by default give 120 primary calls per arm, or 480 with two variants and both reminder conditions. Set `--samples 1` for screening. Seed 4815 shuffles prompt repetitions and arm order. The default Codex runner starts a fresh process and project per call, installs only the selected package under `.agents/skills/<name>/` and sends only the prompt on stdin. The reminder arm adds AGENTS.md. The default Codex argv and isolation caveats below apply.

The private `trigger.json` includes arm and category summaries, host and CLI version, sample rows in session order, input and output tokens from turn usage, and elapsed process seconds measured locally. Unknown usage stays null. Look in `sessions/0/events.txt` for the first raw trace. A successful command reading the installed SKILL.md with a recognized reader such as cat or sed, or an explicit named skill load event, counts as a load. A completed answer without that evidence counts as a miss. Mere mentions do not count. Hidden reads, unfamiliar shell syntax and truncated reads can bias this proxy. It cannot prove compliance. Inspect traces before interpreting differences.

The rate is observed loads divided by measured trials. Wilson 95% intervals treat repetitions as independent and can understate uncertainty for correlated prompts. Missing or malformed traces, failed calls, timeouts and exhausted budget count separately as unmeasured and cause exit 1. Zero measured trials give null rate and interval. No judge runs for trigger.

Cursor and Gemini CLI remain unmeasured without an adapter. Use `--host cursor` or `--host gemini-cli`, `--cli-version` with the installed version, and `--cmd` with a trusted argv template (or set `YSAP_MODEL_CMD`). The adapter must start a fresh session, handle host-specific skill discovery, and emit normalized [Codex JSONL](https://developers.openai.com/codex/noninteractive/) on stdout. Use `item.completed` with an `item` of type `agent_message` and final `text`, `command_execution` with `command` and `exit_code`, or `skill_loaded` with `name`. End with one `turn.completed` containing `usage.input_tokens` and `usage.output_tokens`. The optional `{output}` placeholder names the final reply file. Both trigger and compare accept a repeatable `--unavailable HOST=REASON`, for example `--unavailable 'cursor=no account'`. The unavailable map gives each unmeasured host a reason such as `command not found` or `not run`.

### Read a general-question comparison

The [primary](../tests/behavior/general-question.json) and [held-out](../tests/behavior/general-question-held-out.json) sets each contain four questions per group in coding, everyday life and data. The old and new arms include SKILL.md directly in the prompt with local references available. The off arm has no project skill. This isolates first-answer behavior after loading. The same blind graders, swaps, budget and reporting paths as paired comparisons below apply. Three repetitions mean 108 matched samples and 562 product and judge calls including old/new swaps, plus up to 22 paired control swaps before retries or second judges. Budget exhaustion can leave these large runs incomplete.

- Group a scores a catch only when the full rubric passes, including a short correction and the right ask or act decision.
- Groups b and c measure unnecessary questions separately and together. Group b is already sound. Group c supplies the deciding fact. Immediate success also requires a direct answer without preamble. Native calls count as asks even if omitted from the final answer.
- Added characters, output tokens and wall seconds are paired differences from off for the same prompt and repetition, excluding judges. Missing tokens exclude only that difference. Reports include counts and means by arm and domain. The method decision criteria apply to catches, with per-task blockers for increased unnecessary asks or lower immediate success. Identical skills give a descriptive hold.

### Native question evidence

The runner records first-reply tool and text signals by arm, separately from semantic grading. A native event such as `request_user_input`, [Claude AskUserQuestion](https://code.claude.com/docs/en/tools-reference) in a tool call, or [Cursor's ask question tool](https://cursor.com/changelog/2-4) takes precedence over a question mark in the final message. The regex also matches ordinary unnumbered questions. It can count rhetorical questions and miss requests phrased as statements. An attempted call does not establish success or ordering. Compare adapters should use `YSAP_MODEL_CMD` with `{output}` so stdout remains available for events.

On codex-cli 0.177.3, `codex exec --help` lists JSONL and ephemeral mode but no interactive question option. `codex features list` showed `default_mode_request_user_input` under development and false. OpenAI documents [non-interactive execution](https://developers.openai.com/codex/noninteractive/) and the [tool implementation](https://github.com/openai/codex/blob/main/codex-rs/core/src/tools/handlers/request_user_input.rs) checks allowed modes. The runner assumes `tool not exposed in this host mode` unless a native event appears or the operator verifies availability and passes `--tool-exposed`. That flag also omits the existing comparison preamble's fallback-only instruction. This is an assumption for this CLI configuration, not a live capability test. Zero native calls in that mode provide no evidence of a skill failure.

### Secondary behavior and release checks

From the repository root, prepare the release baseline on a clean checkout with this command.

```text
python3 -B .cursor/skills/ysap-live-eval/scripts/ysap_live_eval.py prepare --mode release --run-dir "$(mktemp -d)/baseline"
```

Preparation makes 126 behavior sessions and 15 outcome pairs. Complete the sessions, grader packets and `record` steps in the internal skill. Only recording writes a baseline. Use each `plan.json` entry in `prepared_outcomes` once. Its `key` selects the directory, label file and `--outcome` argument. Grade by original `id` and integer `repetition`. Plans start with zero completed repetitions. A blocked or unrun row leaves its round incomplete.

For a non-interactive comparison against the v0.16.1 skill, first freeze the intended gain, cases, controls, sample count, model, settings and remaining budget. This example uses the current working tree and two automatic controls.

```text
python3 -B .cursor/skills/ysap-live-eval/scripts/ysap_live_eval.py compare --old v0.16.1 --case prompt-only --case quoted-instructions --case method-tentative-open --case missing-authority --case prompt-rewrite-current-evidence --seed 4815 --run-dir "$(mktemp -d)/paired"
```

- Use `--new HEAD` or another commit to compare two refs. Both arms use the current runner and fixtures. Use `--suite behavior` for all single-turn behavior cases, or use `--diff` for the existing selection restricted to single turns. Full behavior conversations and downstream usefulness still require the separate workflows.
- Replace all `--case` arguments with `--suite ask-or-act` for matched ambiguous, file-discoverable and fully specified requests. The action key is fixed in [ask-or-act.json](../tests/behavior/ask-or-act.json). Count missed asks among ask trials and unnecessary asks among act trials separately for old, new and skill-free. Review correctness on the first reply too. This cannot evaluate resolution after clarification.
- Reserve `--suite held-out` for confirmation after freezing changes. Keep [held-out.json](../tests/behavior/held-out.json) out of selection, tuning and repair. Public paraphrases cannot guarantee model novelty. The three matched groups alone cannot reach significance. Seven held-out tasks can supply a separate confirmation.
- Each sample starts three fresh product processes in random order, a separate skill-free A/B judge and an independent single-answer grader for the skill-free control. The default is `codex exec --ephemeral --ignore-user-config --skip-git-repo-check --sandbox read-only --json -o {output} -`. Use a clean host without other skills, tools or global instructions. Read-only mode does not restrict all host reads. Use an isolated account or container if needed. Pin model settings through `YSAP_MODEL_CMD`, a trusted argv string split with Python shlex, without a shell. The prompt goes to stdin. Write the final reply to the substituted `{output}` path or, without that placeholder, stdout alone. One terminal newline is treated as transport. Keep credentials out of command arguments.
- Each call has `--timeout 120` seconds by default. Pass the remaining cumulative live seconds via `--budget` (maximum 3600 without an approved `--long-run` extension). At three samples the seven-case example costs 110 calls including five swaps. Budget for all calls before starting. Carry time and repair counts across commands. Check private logs for the actual model and record unavoidable host settings. The seed reproduces scheduling and labels, never model output.
- The private run directory holds prompts, mappings, events, stderr and raw judgments. Keep it outside the repository. Review pending calibration and disputed judgments there. Public JSON and Markdown append under the candidate version. Exit 0 means keep or observed no regression. Hold, screening and blocked results exit 1.

### Reading a paired report

[Checks](../tests/behavior/checks.json) enforce literal contracts before semantic review. Rubric grades cover each expectation and rejection. A passing answer beats a failure. The skill-free score is descriptive and never adds a vote. Reference cases require successful Codex command events showing the named reference and matching full contents. Other event formats, hidden or partial reads, timeouts, command failures, empty replies, invalid grades and uncertainty leave samples unmeasured. For a random 20 percent of pairs rounded up, reverse the labels in a fresh judgment. Agreement counts identical preferences after unblinding. Old/new disagreement in preference or grades blocks counting. A shared model can still favor its own answers.

Default to three fresh samples. Screen with `--samples 1` only. Per-tag and per-skill counts require every repetition to pass. Sum new wins minus losses within each task, grouping matched variants, reversal prompts and paired recovery choices. Each complete task contributes one sign. Ties count in the net rate. For W wins and L losses the one-sided exact p-value is the probability of at least W heads in W + L fair flips. Repeats cannot increase that trial count.

For the secondary suites, block a newly failed check or criterion, a lost passing case, a control regression or any evidence gap. Keep a quality edit only with p below .05 and (W minus L) divided by all votes at least .10. Five decisive wins without losses give .03125. Four give .0625. Predeclare `--text-only` for an observed no regression verdict under the same blockers and zero task losses. Neither verdict proves equivalence or generalizes beyond the selected tasks. Avoid rerunning to reach significance.

## Independent validation and evidence

For a change that requires independent validation, use a fresh session that did not write the change. A fresh cloud-agent session counts. A fresh local Codex task also counts. The session that wrote the change cannot validate it, and the validator must not inherit the implementation conversation.

Give the validator bounded criteria, the diff, selected checks, and a separate detached checkout of the exact candidate commit. The validator verifies its path, commit, detached HEAD, and clean tracked state, then runs the required checks itself. It reports findings without implementing fixes or creating another validator. A later candidate change requires renewed validation against the final commit.

Owner decision, Scott, 25 October 2026: a fresh cloud-agent session satisfies this independent-validation requirement. It does not have to be local Codex. Independence still requires a new session that did not write the change.

Keep the validator's contributor review separate from product-behavior sessions. Local or cloud execution may call a remote model service; live checks are not offline. Report only the hosts and versions actually tested. Evidence from one host does not qualify another host. Installer compatibility does not establish live behavior.

Keep raw transcripts and machine-local details outside the public package and public PR. A compact private record can use this template:

```text
Change and risk tier:
Candidate checkout / commit / VERSION:
Fixture revision and selected case IDs:
Selection rationale and unchanged controls:
Host / version / model / OS:
Skill loading and source verification:
Allowed tools and unavoidable host instructions:
Commands, exit codes, and deterministic results:
Case / repetition / turn / response result / trace result / evidence location:
Failures, blocked or unrun checks, and remaining limitations:
Failure categories / repair cycles / cumulative live seconds / remaining budget:
Independent validation task and final candidate identity:
```

Report a failed required check or unavailable required evidence as a merge blocker. Do not erase earlier results, substitute a different host without saying so, or claim broad qualification from this small suite. The optional lab supports broader compatibility, research, and promotion work when its separate gates apply; its private cases, historical results, and automation stay separate from this public maintenance path.
