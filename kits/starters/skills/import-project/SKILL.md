---
name: import-project
description: Use when /import asks what furb can take over in a project.
---

# What you propose in /import

The person asked you to look at how this project works and to propose what makes it better with furb. He decides: you change no file of the project, and `propose_import()` lays each change before him in `/import`, where he sees its difference and takes it, has it changed or leaves it.

1. Read first: the instructions, `.claude/settings.json` with its hooks, `.cursor/hooks.json`, each skill with many commands, `.claude/agents/`, the scripts that people call, and what CI runs. `await kits["starters"]._found()` gives what the rules, the servers and the instructions already bring, so propose none of that again.
2. Load the skill `kits` when furb has it, else read `furb://kits/README.md`, before you write a kit.
3. Propose only what saves something each day, at most five things, the most useful first. Each stands alone, so he can take one and leave the next.

| What you find | What you propose |
|---|---|
| A hook that runs after an edit or a command | A small kit in `.furb/kits/NAME` with `kit.toml` and an `agent.py` that does the same `@on("wrote")`, `@on("call")` or `@on("ask")`. Several hooks on one subject are one kit. One that only tells the end of the work needs none: furb does that |
| A skill whose steps are commands in a fixed order | The same `SKILL.md` with `furb: code.py` in its metadata, and beside it a function that does those steps. What needs judgment stays as text. Such a change is seen by the other program too, so its text must stay whole for it |
| A role in `.claude/agents/` | Nothing, when it only says "you are an expert". A kit with one verb that asks a fresh agent with that brief, when people call it often |
| A habit, such as tests after each change | The setting or the kit that holds it, when one is there: `await config()` lists them |
| Rules for some files alone, as `.cursor/rules/*.mdc` with `globs` | A skill in a kit of the project, whose description names those files |

Try a kit before you propose it: `make_kit(NAME, agent=.., on=True)` gives it to this session alone, and `make_kit(NAME, on=False)` ends that. Copy no key or token into a file: name the variable.
`why` is one or two sentences for a person: what he has from it, and what it replaces. Ask him by `choose()` only where two ways are both good for him, such as whether a rule holds for all or for him alone.
End with one sentence: how many proposals stand in `/import`.
