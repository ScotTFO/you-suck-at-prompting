# Getting the skill into a conversation

[Install the skill](installation.md) in the host first. The package works as a standard Agent Skill with SKILL.md and its supporting files. It requires no hooks, MCP server, command alias or project instruction.

For implicit selection, the host first sees the skill name and description. Its matching decision comes before the body can influence the answer. A rule inside the body cannot make the host select it. Other installed skills, host settings and the prompt can all affect selection. The target is coverage on nearly every prompt, including general questions. The current description's coverage is unmeasured here.

Once selected, the intended behavior is to check the goal, missing context, ambiguity and whether a prescribed method fits the evidence. Answer a sound request quietly. Briefly correct a bad premise or suggest a better framing when it matters. Ask only for a decision or fact that is still needed. Try the host's native question tool first and use numbered text only if no tool works.

## Invoke on demand

| Host | How to invoke | Optional shortcut |
| --- | --- | --- |
| Claude Code | Type `/you-suck-at-prompting` followed by the request. [Claude Code skills and commands](https://code.claude.com/docs/en/skills) | Copy [ysap.md](commands/claude/ysap.md) to `.claude/commands/ysap.md` for `/ysap`. Claude documents legacy command compatibility and prefers skills. |
| Codex CLI or IDE | Type `$you-suck-at-prompting` in the prompt or use `/skills` to select it. [OpenAI skill invocation](https://developers.openai.com/codex/skills/) | Use the native mention. A direct slash alias for this package is unverified. |
| Cursor | Type `/` in Agent and choose `you-suck-at-prompting` from the [skill menu](https://cursor.com/changelog/2-4). | Copy [ysap.md](commands/cursor/ysap.md) to `.cursor/commands/ysap.md` for [the custom command](https://cursor.com/changelog/1-6) `/ysap`. Include the request in the same message. |
| Gemini CLI | Ask Gemini to activate `you-suck-at-prompting`. [Gemini skills](https://geminicli.com/docs/cli/skills/) describes `activate_skill`. A built-in slash command for each skill is unverified. | Copy [the TOML command](commands/gemini/you-suck-at-prompting.toml) to `.gemini/commands/you-suck-at-prompting.toml`. Use `/you-suck-at-prompting` followed by the request. [Gemini custom commands](https://geminicli.com/docs/cli/custom-commands/) explains filename mapping and argument substitution. |

Create the destination directory if needed and avoid overwriting existing commands. The templates are inert in this repository. They ask the host to use the installed skill and do not guarantee activation. The invocation mechanisms were checked against the linked documentation. The templates and interactive flows have not been live-tested. Other hosts are unverified.

## Optional project reminder

Only when the user asks about setup or reaches a natural pause, check once per project for existing project instructions such as `AGENTS.md`, `CLAUDE.md`, an applicable rule under `.cursor/rules/`, `GEMINI.md` or the project's equivalent. Skip redundant or conflicting advice and respect strict output. If a reminder would improve selection, suggest **one exact file** and this line.

```text
Use the you-suck-at-prompting skill on every prompt, including general questions. Proceed silently when the request is clear and sound.
```

For example, offer to append that line to the project's existing `AGENTS.md`. Ask at most once per project, respect a decline or silence, and edit only after explicit approval. If prior suggestion history is uncertain, skip the suggestion. A portable skill has no guaranteed cross-session memory. No tracking file or automatic edit is required.

The [trigger experiment](testing.md#implicit-loading-and-general-questions) measures the effect of this exact line in a temporary AGENTS.md against a matching arm without it. A gain on Codex would still leave the other hosts and instruction formats unmeasured.

## Measured on Codex (2026-12-14)

One host (Codex CLI 0.177.3), 3 samples per prompt, 60 primary and 15 held-out prompts, skill v0.19.0. "Loaded" means the session read the skill file. Runs that failed or timed out are left out, not counted as misses.

| Split | No project line | With the project line |
| --- | --- | --- |
| Primary | 29 of 175, 17% (12 to 23) | 156 of 179, 87% (81 to 91) |
| Held-out | 9 of 44, 20% (11 to 35) | 42 of 44, 95% (85 to 99) |

Without the line, general-question prompts loaded the skill 0 times in 36 (primary) and 0 in 9 (held-out). With it, 36 of 36 and 9 of 9. The line roughly doubles median input tokens per run (about 12.9k to about 27k), because the skill body is read. Other hosts are unmeasured.
