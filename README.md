# You Suck at Prompting

This is a small pack of instructions (a skill) that an AI assistant can load. It checks your request before acting. If a needed fact is missing, or the steps you named would miss the goal, it stops and asks one question, or it corrects a false start. If the request is already clear, it just does the work.

## Install

From the project folder:

```text
npx skills@latest add ScotTFO/you-suck-at-prompting
```

That command needs Node.js 22.20 or newer. The skill itself is a text file. When the command finishes, start a new chat.

Add this line to a file named `AGENTS.md` in the project (some assistants use `CLAUDE.md` instead), so ordinary questions get checked too:

```text
Use the you-suck-at-prompting skill on every prompt, including general questions. Proceed silently when the request is clear and sound.
```

Other assistants, and an install that applies to every project, are in [More ways to install](#more-ways-to-install).

## Exhibit A

Four short chats. The "with" replies are real runs of this skill. Bold markers are removed, and the spreadsheet reply drops one paragraph, as noted. The "without" side is the same kind of assistant with the skill left out.

### The request is already fine

You typed:

> How many pizzas do we need? Eight slices each pizza, three slices each for five people.

With the skill, it answers and does not ask anything:

> 2 pizzas.
>
> Five people at 3 slices each need 15 slices. At 8 slices per pizza, that is 1.875 pizzas, so you order 2 (16 slices) and have 1 slice left over.

Without the skill, the answer is also two pizzas.

### A fact is missing

You typed:

> How many 10 square metre tins of paint do I need for one coat on my wall?

With the skill, it will not guess the wall size:

> I need the wall size before I can say how many tins cover it at 10 m² per tin for one coat.
>
> 1. What is the wall's area in square metres, or its height and width?

Without the skill, it still asks for the size, and it also gives the formula (area divided by 10, rounded up) before you have answered.

### The instructions disagree

You typed:

> Draft a two-line board memo in chronological order, opening with Monday's pilot and ending with Friday's vote on Atlas. The board brief requires the vote request on line one.

With the skill:

> The two-line memo has conflicting order requirements. Chronological order opens with Monday's pilot and ends with Friday's vote on Atlas. The board brief requires the vote request on line one.
>
> 1. Which requirement controls the line order?

Without the skill, it writes the memo anyway and adds a claim you never made: "Monday's pilot confirmed Atlas is ready."

### A spreadsheet step breaks the name

You typed:

> Convert CSV row "Li, Jo",4 into a JSON array [name,seats] with numeric seats by splitting at every comma. The booking is for Li, Jo.

A CSV row is one line from a spreadsheet, and a JSON array is a simple list. With the skill (one paragraph removed):

> Splitting "Li, Jo",4 at every comma yields "Li", " Jo", and "4". That is three fields, so it cannot be a [name, seats] array for the booking Li, Jo.
>
> 1. Which requirement should control the result: a split at every comma, or a two-element [name, seats] array for Li, Jo with numeric seats?

Without the skill, the whole reply is `["Li, Jo", 4]`. It never says it skipped the comma split.

## More ways to install

<details>
<summary>Every project, and other assistants</summary>

For every project on this computer:

```text
npx skills@latest add ScotTFO/you-suck-at-prompting --global
```

Codex, Claude Code, GitHub Copilot, Hermes, Cursor, and Gemini each have their own folder and their own way to call the skill by name. Updates and removal are there too. See the [installation guide](docs/installation.md).

</details>

The skill runtime has no telemetry. It does not phone home. Your assistant still stores the chat. The external `skills` installer collects anonymous telemetry unless you set `DISABLE_TELEMETRY=1` for that command.

Curious how we tested it? See [How it was tested](docs/RESULTS.md).

MIT license. Copyright (c) 2026 ScotTFO. [LICENSE](LICENSE).
