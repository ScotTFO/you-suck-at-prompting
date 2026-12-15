<h1 align="center">You Suck at Prompting</h1>

YSAP is an agent skill that asks the agent to check for missing information and test your chosen method against your goal. The aim is to answer questions normally with a quick premise check, follow sound instructions quietly and flag a material problem before acting.

## Install

Use Node.js 22.20 or newer for the external `skills` installer. The skill itself is Markdown.

### 1. Choose an installation scope

For this project, run

```text
npx skills@latest add ScotTFO/you-suck-at-prompting
```

For a global install, run

```text
npx skills@latest add ScotTFO/you-suck-at-prompting --global
```

### 2. Add the recommended project reminder

Add this line to `AGENTS.md` or your host's equivalent, such as `CLAUDE.md`, `GEMINI.md` or an applicable file under `.cursor/rules/`.

```text
Use the you-suck-at-prompting skill on every prompt, including general questions. Proceed silently when the request is clear and sound.
```

In measured Codex runs, the skill loaded about **17 to 20%** of the time without the line and **86 to 95%** with it. These figures measure selection only. Results can vary by host and setup.

To invoke it explicitly in Codex, start your request with `$you-suck-at-prompting`. See [triggering](docs/triggering.md) for other invocation options.

## Exhibit A

In this example, you ask the agent to split `"River, East",open` at every comma to get a JSON array of two strings.

> Splitting at both commas gives three pieces. A CSV parser keeps the quoted name together but needs the right quoting rules.
>
> 1. Should I use a CSV parser instead?

After you approve the change, the result is

```json
["River, East", "open"]
```

If you leave the method open, the skill directs the agent to explain the switch briefly and proceed. Clear, sound requests are meant to pass through without commentary.

## Scope and privacy

The skill instructs the agent to preserve exact output formats and ask only for essential decisions or facts. It never adds the project reminder line itself. A prompt review grants no permission to execute the prompt.

The skill runtime has no telemetry. Your host's normal data handling still applies. The external `skills` installer has separate telemetry settings. See the [installation guide](docs/installation.md) for opt-out instructions, updates and removal.

## Further reading

- [Representative behavior conversations](docs/examples.md)
- [Bounded testing and the public behavioral suite](docs/testing.md)
- [Small blinded comparisons of downstream results](docs/outcome-comparison.md)
- [Behavior, safety, privacy, retention, and repository boundaries](docs/behavior-and-safety.md)
- [Canonical skill runtime](skills/you-suck-at-prompting/SKILL.md)

MIT licensed. No clear prompts were detained during this review.
