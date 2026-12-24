<div align="center">

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/mark-dark.svg"><img src="docs/mark.svg" width="72" alt="The mark of furb"></picture>

# furb

**A coding agent with a terminal UI that acts by writing Python. In one reply it can edit files, run commands side by side, start other agents and use their answers, without going back to the model between the steps.**

[Install](#install) · [The first hour](docs/start.md) · [Commands](docs/commands.md) · [Settings](docs/settings.md) · [AGPL-3.0](LICENSE)

<img src="docs/film.webp" width="900" alt="A run in the window of furb: the model finds three changed files, starts an agent for each, waits for their answers, runs the tests, and says what was wrong and what it left open">

<sub>A real run of Claude Sonnet 5.6 on a small project with four planted bugs: about 40 seconds and $0.10 at list price, shown at twice the speed. <a href="docs/film.json">Everything the models wrote in it</a>.</sub>

</div>

The prompt:

> Give each changed file an agent of its own to review and fix, until every test passes.

What the model wrote once it knew which files had changed. Only the text of the brief is shortened here:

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

That is one reply. The program waits for all three agents, collects their reports and runs the tests, and only then does the model read anything: the reports and the test result together. In this run the main agent made 4 requests, and the three others 9 together. They work in the same folder, and the full brief tells each one which file is its own.

We gave Claude Code the same prompt and model, three times each. It also starts agents and also got every test to pass. furb made 10 to 13 requests against 18 to 20 and cost $0.09 on average against $0.20. It was slower: about 42 seconds against 29.

## Why furb

Any agent can write a script and run it in a shell. In furb the script *is* the agent: the same program can edit files, search the web, start other agents, ask them for a typed answer and decide with an `if` what to do next. It helps most when a job has many similar parts, such as one change in forty files: one loop edits each file, runs its tests and prints only the failures. For a single feature it needs about as many replies as others do, as the [table](#measured) shows. If a statement fails, the program stops there, and the model reads the error and what already ran.

**Variables and functions are kept.** `own` and `reports` can be used in the next reply, and tomorrow. After a restart furb replays the Python and takes the result of each command from the log of the session, so no command runs twice. For that, this Python has most of the standard library but no direct access to files or the network: it goes through calls such as `bash` and `read`. Your project's own packages run where they always do, in a command.

**One agent can ask another model.** The answer is a Python value:

```python
diff = await bash("git diff")
judge = await start_agent("judge", "codex/gpt-6.3-astra")
if await ask(bool, f"Can this change lose data?\n{diff}", judge):
    say("Do not merge this yet.")
```

**You can step in at any time.** Write while it works, and it reads you at its next step. Stop one command and let the others continue. Open any agent and talk to it. Rewind to any earlier message, and restore the files if you want. What a command changed elsewhere, such as in a database, cannot be undone.

**Several people can share a session.** Invite somebody into your session over SSH. You decide whether they may only read, or write messages too. Whoever can write to an agent can have it run commands as you, so give that only to people whom you would give a shell.

**You can change furb while you use it.** Ask for "the open pull requests in the sidebar". furb writes a kit, which is a small Python plugin, and your open window loads it without a restart. Most of what comes with furb is a [kit](docs/kits.md) too, so you can turn it off, change it or replace it.

**You can read the whole prompt.** The first request of a new session has about 10,400 tokens, as Claude Sonnet counts them, against 18,400 in Claude Code and 2,500 in Pi. Four fifths of it are [the engine](crates/furb-agent/text/engine.py) and the kits that are on by default, and the rest is [the instructions](crates/furb-agent/text). The engine is the Python source of furb's own functions, which the model reads as their documentation. Your own `AGENTS.md` or `CLAUDE.md` and each kit that you add come on top. The window shows how many tokens each part takes.

## Measured

Ten feature requests in ten open source repositories, each judged by tests that the agent never saw. The tasks are from [DeepSWE](https://github.com/datacurve-ai/deep-swe). They were chosen before the first run: we sorted all tasks by the hash of their names and took the first ten from ten different repositories that can run on a Mac. Opus is expensive, so beside Claude Code it has played three of them. One try for each task, medium effort. Each model stands beside the agent of its own maker. Cost, replies and time are averages per task, at list price:

<!-- made by docs/measured.py -->
<picture><source media="(max-width: 767px) and (prefers-color-scheme: dark)" srcset="docs/measured-narrow-dark.svg"><source media="(max-width: 767px)" srcset="docs/measured-narrow.svg"><source media="(prefers-color-scheme: dark)" srcset="docs/measured-dark.svg"><img src="docs/measured.svg" alt="Claude Sonnet 5.6: furb solved 9 of 10 for $0.49, 10 replies and 7.1 minutes, Claude Code solved 8 of 10 for $0.80, 13 replies and 8.1 minutes. Claude Opus 5.6: furb solved 2 of 3 for $1.35, 10 replies and 19.7 minutes, Claude Code solved 3 of 3 for $2.28, 14 replies and 14.8 minutes. GPT-6.3 Astra: furb solved 8 of 10 for $1.56, 50 replies and 10.7 minutes, Codex solved 8 of 10 for $1.55, 43 replies and 8.4 minutes."></picture>

<details>
<summary>The same numbers as a table</summary>

| Model | Agent | Solved | Cost | Replies | Minutes |
|---|---|---|---|---|---|
| Claude Sonnet 5.6 | furb | 9 of 10 | $0.49 | 10 | 7.1 |
|  | Claude Code | 8 of 10 | $0.80 | 13 | 8.1 |
| Claude Opus 5.6 | furb | 2 of 3 | $1.35 | 10 | 19.7 |
|  | Claude Code | 3 of 3 | $2.28 | 14 | 14.8 |
| GPT-6.3 Astra | furb | 8 of 10 | $1.56 | 50 | 10.7 |
|  | Codex | 8 of 10 | $1.55 | 43 | 8.4 |

</details>
<!-- end of what docs/measured.py makes -->

With Sonnet, furb cost about 40 percent less per task than Claude Code. With Astra it solved as many tasks as Codex for the same money, and took a quarter longer. With Opus it lost one task that Claude Code solved: it spent 23 of its 30 minutes on two plays of a long test suite, and each agent is stopped after 30. It cost less there and took longer, but three tasks are too few to tell either from chance.

Each task was run once, so expect other numbers on yours, and ten tasks are too few to say which agent solves more. The three models played with three different builds of furb. No build had played the ten tasks before Sonnet did. Later builds have repairs that came from faults seen in some of them. An older build had played five others of the ten with Opus, where furb solved two and Pi three. They are not in the chart, since repairs of furb came from those runs and Claude Code did not play them. Two tasks with Astra were played again by furb, after a repair of a fault that they had shown, and the chart shows the second play. Pi, with Sonnet on the same ten tasks, solved nine as furb did and cost $0.60 a task. The machine was busy with other work, so all times are longer than on an idle one. [Every run that was judged is recorded](xtask/bench/runs.jsonl). Three with Sonnet, two of furb and one of Claude Code, were cut by the machine before that, and played anew.

<details>
<summary>Intervals, versions, and how to run it yourself</summary>

The 95% interval of the saving with Sonnet is 31 to 45 percent against Claude Code, over the ratios of the ten tasks. With Astra, furb took 1.04 to 1.51 times as long as Codex, and 0.77 to 1.25 times the money. With Opus it cost 0.24 to 1.37 times as much as Claude Code, and took 0.93 to 2.16 times as long. Versions: furb `bc7f4a56b` for Sonnet, `690606642` for Opus and `4fc7e837d` for Astra, Claude Code 2.1.357, Codex 0.180.0, Pi 1.10.0. The numbers come from `cargo xtask compare table --model sonnet --tasks ten --label bc7f4a56b`, and from the same line with the model and the build of the others.

You need a Mac with Rust, git, uv, npm and Go, a clone of this repository, the programs `pi` and `claude`, and a file with the token that `claude setup-token` prints. One round with Sonnet uses about $19 at list price, and it does not start until you allow that with `BENCH_BOUND`.

```sh
cargo build --release -p furb
cargo xtask compare prepare furb,pi,claude --tasks ten
BENCH_BOUND=20 cargo xtask compare play 1 furb,pi,claude --tasks ten \
  --furb target/release/furb --root . --label mine --token <file>
```

</details>

## Install

> [!WARNING]
> **furb runs every command as your user, without asking, and has no spending limit by default.** We chose that so that work continues while you are away. To be asked before commands such as `sudo`, `rm -rf` and `git push`, and before an agent has spent more than $5, run this right after the install:
>
> ```sh
> furb config kits.guard.on true
> furb config kits.ceiling.on true && furb config kits.ceiling.usd 5
> ```
>
> The rules of [guard](docs/settings.md#guard) catch mistakes. They do not stop a program that hides what it does. For code that you do not trust, run furb in a container or a virtual machine.
>
> **We recommend an API key for Claude.** With a subscription, furb runs the official `claude` program, and only that program uses your login. But we do not know whether [Anthropic's terms](https://code.claude.com/docs/en/legal-and-compliance) allow this, and Anthropic could restrict your account.

```sh
curl -fsSL https://github.com/uael/furb2/releases/latest/download/install.sh | sh
```

It runs on a Mac with Apple silicon and on Linux, on x86_64 and arm64. On Windows it runs in WSL 2, the Linux that comes with Windows: type `wsl --install` in PowerShell, open the Ubuntu that this brings, and run the same line there. Where the machine has no `python3` of 3.9 or newer, the installer brings one that only furb uses, another 24 to 32 MB to download.

[The script](xtask/install.sh) downloads one archive of about 20 MB, compares its SHA-256, and unpacks about 60 MB into `~/.local/share/furb`. It puts a link at `~/.local/bin/furb`, and one marked line into the startup file of your shell when that folder is not in your `PATH` yet. It needs no `sudo`.

- **Update:** run the same line again. It lists what is new, and open sessions change to the new version by themselves.
- **What keeps running:** one process for each session that has something to do, so its work continues after you close the window. Ten minutes after nobody needs it any more it ends by itself, and your next message brings the session back as it was. At rest it takes 10 to 40 MB of memory. `furb sessions` lists your sessions, and `furb stop` in a folder ends all work there.
- **Remove:** add `-s -- --remove`, as in `curl -fsSL .../install.sh | sh -s -- --remove`. While a window is open or a session still works, it takes nothing away and names the command that ends that work. Your sessions stay in `~/.furb` and your settings in `~/.config/furb`, until you delete them.

Then open it in the folder of your project, and say what you want:

```sh
cd my-project
furb
```

furb needs a model, and looks for what you already have:

| You have | What furb does |
|---|---|
| An Anthropic API key | Set `ANTHROPIC_API_KEY` before you start furb. **If you are also signed in to a Claude subscription, furb uses the subscription** until you run the command below |
| A Claude subscription, with Claude Code signed in | It is used through the `claude` program. Read the warning above first |
| A ChatGPT subscription | `/codex_login` signs you in |
| An API key of OpenAI, Gemini, OpenRouter or [another provider](docs/settings.md#openai) | It reads the usual variable, such as `OPENAI_API_KEY`, or the file or keychain entry that you name |
| A key of any other provider on [models.dev](https://models.dev) that speaks the OpenAI format | `/add_provider <name>` adds it |
| Ollama, LM Studio or llama.cpp on this machine | Their models are in the list |

To use only the API key for Claude:

```sh
furb config kits.claude.accounts '[{ name = "api", key = { env = "ANTHROPIC_API_KEY" } }]'
```

Without the window, for a script or CI:

```sh
git diff | furb run "Review this change. Reply with only the worst problem."
```

## Coming from Claude Code

| Yours | In furb |
|---|---|
| `CLAUDE.md`, including the ones in your home folder and in subfolders | Read unchanged, as is `AGENTS.md` |
| Skills and commands, including those from plugins | The files work unchanged. You call one with `$name` |
| MCP servers of `.mcp.json`, of Claude Code and its plugins | They work unchanged once you turn on the kit: `furb config kits.mcp.on true` |
| Your model and effort | Taken at the first start |
| Hooks and permission rules | Not read, so your deny rules do not apply here. [guard](docs/settings.md#guard) can ask you before a command runs, and a [kit](docs/kits.md) can run code at each event |
| `/resume` | `furb` in the same folder resumes its session. `/clear` starts over with an empty context, `furb sessions new` begins a second session, and `/sessions` lists them all |

## What a session survives

| When | What happens |
|---|---|
| You close the window | The work continues. Open furb in the same folder to see it again |
| furb is killed, or updated while it works | Running commands keep going, and the session picks them up again |
| The machine goes down | The conversation, the variables and each finished result are kept. A command that was cut is reported to the agent as cut, and furb does not start it again by itself |
| The context fills up | At 250,000 tokens, or earlier with a smaller model, the agent chooses what to keep. Its variables and functions stay |

[One of our checks](xtask/check/kills.py) kills furb at random moments and looks for anything that was lost or done twice. Its last long run, on 23 December 2026, killed it 300 times and found neither.

## Read on

| You want to | |
|---|---|
| find your way around the window | [The first hour](docs/start.md) |
| look up a command | [Commands](docs/commands.md) |
| see every setting and every kit | [Settings and kits](docs/settings.md) |
| teach furb something new | [Write a kit](docs/kits.md) |
| call furb from a script, from CI or from another agent | [Drive furb](docs/drive.md) |
| work on furb itself | [AGENTS.md](AGENTS.md), for people and for models |

## Status

furb is young and changes every day. It is built with furb. It sends no telemetry: what leaves your machine goes to the model that you chose, or is sent by a command or a kit that you use.

**License.** furb is open source under [AGPL-3.0](LICENSE). You can use it at work, change it and host it for yourself, and what you write with it is yours. If you give a changed furb to others, or let them use it over a network, you publish your changes. A [kit](docs/kits.md) that you write can have [any license](LICENSE-KITS). The repository is called furb2 because this is the second furb, written from scratch.
