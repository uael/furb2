<div align="center">

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/mark-dark.svg"><img src="docs/mark.svg" width="72" alt="The mark of furb"></picture>

# furb

**A coding agent with no tool calls. Each reply of the model is a Python program, which runs while the model is still writing it. The same programs can change furb itself: ask for a new part of the window or a new habit of the agent, and it is there in the session that you have open.**

[Install](#install) · [The first hour](docs/start.md) · [Write a kit](kits/README.md) · [Why it is so](docs/design.md) · [AGPL-3.0](LICENSE)

</div>

You say:

> Give each changed file an agent of its own to review and fix, until every test passes.

A model wrote this once it knew which files had changed. Only the text of the brief is shortened:

```python
async def own(file):
    name = await start_agent(file.removesuffix(".py"))
    return await ask(str, f"""Review and fix {file} [...]
Answer with a short report: what was wrong, what you changed, and anything doubtful you left alone.""", name)

files_changed = ["cart.py", "invoice.py", "stock.py"]
reports = await asyncio.gather(*map(own, files_changed))
for f, rep in zip(files_changed, reports): print(f"== {f}\n{rep}")
print(await bash("python3 -m unittest test_shop 2>&1; git status --short; git diff", ok=None))
```

That is one reply. The program waits for three agents, collects what they say and runs the tests, and only then does the model read anything: the reports and the result together.

## What is different

| | What the model writes | When it runs |
|---|---|---|
| Tool calls, as in Claude Code, Codex and Pi | the name of a tool and its arguments | after the call is complete, and each result goes back to the model |
| A code mode | a script, as the input of one tool | after the script is complete |
| **furb** | **only the program, with no text around it** | **each statement as soon as it is written, in a Python that stays** |

- **Work begins before the reply ends.** The tests run while the model still writes what to do with their result.
- **Everything is a value in one language**: the output of a command, the typed answer of another agent, your own choice. The model puts an `if` or a loop around them where others need another round. It helps most when a job has many similar parts.
- **Names stay.** A function that the model wrote an hour ago is there tomorrow, also after a restart, and no command runs twice for it.
- **You can read all of it.** What a model reads at its start is [the source of the engine](crates/furb-agent/text/engine.py) that runs its replies, some 4,000 tokens, and a few lines for each kit. The window shows what each part takes.

That a model acts better in code than in JSON is not our idea: [CodeAct](https://arxiv.org/abs/2402.01030) showed it in 2024.

## It extends itself

> Keep the result of the tests in the top row of my window, and run them again by yourself after each file that you change.

No setting does that. The model writes a kit: a folder with a little Python that adds a command, a habit of the agent or a part of the window. The open window shows it with no restart. One more sentence, such as "keep this in all my projects", moves it there. A kit can also bring the program that asks a model. Most of furb is made of kits, in this repository and beside it, and you can read, replace or turn off each one. One that fails shows one line, and the rest goes on.

## What a session survives

| When | What happens |
|---|---|
| You close the window | The work goes on. `furb` in the same folder shows it again |
| furb is killed, or updated while it works | Commands keep running, and the session takes them up again |
| The machine goes down | The talk, the names and each finished result are kept. A command that was cut is told to the agent as cut, and does not begin again by itself |
| The context fills up | The agent writes down what the work taught, then chooses what to keep. Its names stay |

## Install

> [!WARNING]
> **furb runs every command as your user, and asks for no approval.** So it goes on while you are away. Nothing in it can stop a program that means harm. For code that you do not trust, or to be sure, run furb in a container or a virtual machine that holds only what it may touch.

```sh
curl -fsSL https://github.com/uael/furb2/releases/latest/download/install.sh | sh
```

It runs on a Mac with Apple silicon and on Linux, on Windows in WSL 2. The same line updates it, and open sessions go over to the new version by themselves. With `-s -- --remove` behind it, it goes away. Your sessions stay in `~/.furb` until you delete them.

```sh
cd my-project
furb
```

`/login` connects a model: Claude, ChatGPT, OpenRouter or any service that speaks the format of OpenAI, by a subscription or by a key. A model of Ollama, LM Studio or llama.cpp on this machine is in the list by itself.

> [!NOTE]
> A subscription of Claude is used through the official `claude` program alone. We do not know whether [the terms of Anthropic](https://code.claude.com/docs/en/legal-and-compliance) allow that, and they could restrict your account. A key of their API has no such doubt.

Without a window, in a script or in CI:

```sh
git diff | furb run "Review this change. Reply with only the worst problem."
```

**You come from Claude Code?** Your `CLAUDE.md`, `AGENTS.md`, skills and commands work unchanged. Hooks and permission rules are not read, so your deny rules do not hold here. `/import` looks at what else a project has.

## Read on

| You want to | |
|---|---|
| find your way around | [The first hour](docs/start.md). In furb `/help` has each key and command, and `/config` each setting |
| teach furb something new | [Write a kit](kits/README.md) |
| know why it is made so | [The decisions](docs/design.md) |
| work on furb itself | [AGENTS.md](AGENTS.md), for people and for models |

furb sends no telemetry: what leaves your machine goes to the model that you chose, or is sent by a command or a kit that you use.

It is open source under [AGPL-3.0](LICENSE): use it at work, change it, host it for yourself, and what you write with it is yours. Who gives a changed furb to others, or lets them use it over a network, publishes the changes. A kit that you write can have [any license](LICENSE-KITS).
