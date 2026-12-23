# furb v2

A harness in which each reply of a model is a Python program that runs at once, in a session that people and models share.

| Folder | What it is |
|---|---|
| `text/` | what each model reads: the engine, which is also the code that runs, and the instructions. furb sends both, so neither is a note |
| `interpreter/` | the kernel and the Python in WebAssembly that run that code |
| `kits/<name>/` | all of one power: `agent.py`, `check.py`, and when it needs them `window.py`, `skills/` and a program. The core names no kit and works without any |
| `window/` | each widget, in Python that Rust draws |
| `crates/` | the daemon and what it stands on. The contract of a crate is its `lib.rs` |
| `check/` | the proofs, each one file that says in its head what it needs. `cargo xtask check --list` names them |
| `docs/` | what a person can do with furb, in the order in which it is wanted, and where furb goes |
| `.agents/skills/` | how each part is decided and made |

## How to work here

- What one folder needs stands in its `AGENTS.md`: its invariants, its traps, how it is tested, its decisions. furb names it at your first look there, and brings it with your first change, together with those of the folders above. Read it before you judge what is there. In another harness, read it yourself. What is private or under way there stands in `AGENTS.local.md` beside it, which git ignores and its owner alone writes.
- A craft or a procedure stands in a skill. Load the one whose description fits before the first edit, and `design` when you decide something. `$name` in a message loads one in furb, and `.claude/skills` holds them for Claude Code.

| You want to | Do | It takes |
|---|---|---|
| use furb as it stands | `target/ready/furb`, the newest that landed, with the texts that landed with it. `FURB_ROOT=$PWD target/ready/furb` takes the texts of your tree, and `cargo xtask run` its Rust too | none, or a build |
| know what is wanted next in your part, and what holds | `python3 check/stories.py --open <folder>` | 1 s |
| see what an agent reads of a kit | `uv run -q --no-project -p 3.15 python -B check/kit.py NAME --play "<program>" "/<command>"` | 2 s, no build |
| ask the real program a question | a function in a file, by `.agents/skills/testing/probe.py` | seconds, no build |
| know what a session did, and what it waits for | `python3 check/log.py <its folder>` | 1 s |
| know what broke here before, and what holds it now | `uv run -q --no-project -p 3.14 python -B check/lessons.py <file or word>` | 1 s |
| look at the window | `check/eye.py`, whose head gives its words | 5 s |
| prove your change | `cargo xtask try <your paths> -- <command>`, on main with your files alone, so no open edit of another breaks it. The command is a check of your part, as the skill `testing` names them, such as `cargo xtask check walks window:mouse`. With no name it plays all that differs from main, the open edits of others too | 1 to 15 s |
| bring it into main | `cargo xtask land '<title>' <path>..`. It commits these paths alone, waits for their build and for nothing else, and the checks run on main after it | 10 to 60 s |
| begin a kit | `cargo xtask new kit NAME` | none |

- All work in one tree, and each part has an expert: `.furb/furb.toml` names them. The skill `team` says how they work, and `coordinate` what is so here: load it before you land, build beside others or open a worktree.
- What a person says of the product becomes a line of `docs/stories.toml` or a rule in its place, in the same hour. No list keeps his words: `docs/AGENTS.md` says how.
- Everyone waits for `cargo xtask check` at each step, so make it faster before you add to it.
- The first check in a clone puts two hooks in place: one refuses a commit by hand on `main`, the other pushes each commit to `origin` and tells what it broke. In a clone for a try take the remote away first and work on a branch, since the hook refuses a commit on `main` there too.
- What a person or a kit sets is TOML: one `furb.toml` of the user, one of a project, `kit.toml` of a kit.
- **Where a lesson or a rule of this repository goes**: to the first of these that can hold it, and there once. A type or a check. A comment beside the code. The `AGENTS.md` of the folder, for what only the work in that folder needs: here such a file does load where it applies, since furb names it at the first look there and brings it with the first change. A skill, for what several folders need. This file, for what each task needs. Any other Markdown comes back to nobody after a compaction.
- This repository is written for strangers: no name, path, account or word of a person.

## What must hold

These criteria judge furb v2. The design does not: it is the best answer so far, and it may change at any time, also as a whole.
Only the owner moves a criterion. A bound marked * is a proposal of the agent, and any other comes from the words of the owner.

Each check goes through what a person or a program can reach from outside: the command `furb`, its socket and its files. So the same checks
judge any other design. A check has a control that must fail, and says that it saw it. No state is written here.

| Id | What must hold | Measure and bound | Check |
|---|---|---|---|
| survive-kill | furb can be killed at any moment and nothing is lost or done twice | 1,000* kills at random moments, with a program that waits, commands and a reply in flight: 0 faults | python3 -B check/kills.py --plant && python3 -B check/kills.py 1000 && python3 -B check/review.py --plant child && python3 -B check/review.py child |
| survive-build | A session never stops, and it always runs the newest build | 3* builds take over in turn while work runs: 0 programs, commands or replies cut | python3 -B check/builds.py history |
| open-fast | A session opens fast, whatever its past | A session as large as the largest of furb-land opens in 15 s at most, and with 500 MB* at most | python3 -B check/open.py |
| no-lost-word | What a person sent is there once | The link is cut and furb is killed around 1,000* messages: each stands once, and each shows as received within 1 s* | uv run --no-project -p 3.15 --with pyte python -B check/sent.py --plant && uv run --no-project -p 3.15 --with pyte python -B check/sent.py && python3 -B check/review.py --plant unread gone && python3 -B check/review.py unread gone |
| never-silent | Nothing stands still without saying why | At each moment each open request names what it waits on, since when, and who can act: 0 exceptions | python3 -B check/silent.py --plant && python3 -B check/silent.py && python3 -B check/review.py --plant room shared && python3 -B check/review.py room shared |
| runs-alone | Work goes on for a night with nobody there | 8 hours* with open items, while limits, a lost network, hung replies and kills are injected: every item ends or names who must act | uv run -q --no-project -p 3.14 python -B check/night.py --plant && uv run -q --no-project -p 3.14 python -B check/night.py 28800 |
| no-drift | The same events give the same session | Every session that v2 made of itself plays again with 0 different calls | python3 -B check/again.py |
| small-text | A model reads little before it starts, and no useful power is ever cut for that | 6,000 tokens for the engine with agents, compaction, memory and skills, and 2,000 for the instructions | uv run --no-project --with tiktoken python check/size.py |
| cached | What was read is not paid again | On real work with Claude, 95%* of the input comes from the cache, and the first request of a copy reads its source from there | uv run -q --no-project check/cached.py |
| cheaper | v2 does the same work for fewer tokens | 10* real tasks with hidden tests, one model: at least as many solved as Claude Code and Pi, with fewer tokens | open: bench/bench.py plays 5 tasks with hidden tests, and gives a table and no verdict yet |
| self-aware | A model understands what runs it | It answers 20* questions on what wakes it, what survives and how to change it: 18* right, with no other text. Of its replies, 2%* at most are refused for a wrong use | paid: uv run -q --no-project check/aware.py |
| extend-window | A person changes his own window from inside furb | From the end of the text of the widget to its display: 0.5 s*, with no build and no restart, and the draft and the caret stay | uv run --no-project --with pyte python check/window.py --plant widget && uv run --no-project --with pyte python check/window.py widget |
| like-pi | A kit can do with the window what an extension of Pi can | Each door of the UI interface of Pi has an example that works here | uv run --no-project --with pyte python check/window.py --plant pi && uv run --no-project --with pyte python check/window.py pi |
| core-alone | furb works without its built-in kits, since the core knows none of them | The same walks and one real task pass with no kit, and no file of the core names one | uv run -q --no-project -p 3.14 python -B check/apart.py && uv run --no-project -p 3.14 --with pyte --with taplo python -B check/alone.py --plant none && uv run --no-project -p 3.14 --with pyte --with taplo python -B check/alone.py none |
| same-power | Everything that a person can do an agent can do, and the other way round | Each action is run once as a function and once as a command, and gives the same events: 0 actions with one door alone | uv run --no-project -p 3.15 --with pyte python -B check/doors.py |
| no-privilege | Nothing that comes with furb has a power that a stranger lacks | Each built-in kit, agents and Claude too, is replaced by a copy from another folder, and all criteria still hold | uv run --no-project -p 3.14 --with pyte --with taplo python -B check/alone.py --plant strangers && uv run --no-project -p 3.14 --with pyte --with taplo python -B check/alone.py strangers |
| many-people | Several people work in one session from the start | Two people on two machines and two agents: each author is right, a lost right acts at once, and talk between people wakes no model | uv run --no-project --with pyte python check/window.py people |
| builds-itself | v2 is built in v2 | From the first day that it can, each commit is made in a session of v2 | uv run -q --no-project check/built.py |
| improves-itself | A fault of a session becomes a repair of furb | A planted fault becomes a scenario that fails, then a change that passes, then runs in the open session, with no person. The loop cannot edit its judge | cargo xtask check repair |
| lands-fast | A feature lands in seconds | From the last word of a change to its landing: 10 s* for a kit and 60 s for Rust | uv run -q --no-project check/landed.py |
| one-check | One command says whether a change is right | 30 s at most for all, and the same verdict in 40* runs at rest and under load | asked: python3 -B check/steady.py --control && python3 -B check/steady.py |
| small-code | One person can read it all | 12,000 lines of Rust that ship at most, tests and documentation not counted, and no correct code is cut to meet it. A line of more than 140 characters counts as two | uv run --no-project --with tiktoken python check/size.py |
| no-old-fault | No mistake of furb-land comes back | Each entry of the account of its mistakes has a scenario that passes, or the reason why it cannot happen | uv run --no-project -p 3.14 python -B check/lessons.py --whole mistake |
| good-parts | What was good is not lost | Each entry of the account of its good parts passes, or the owner accepted its loss | uv run --no-project -p 3.14 python -B check/lessons.py --whole good |
| config-easy | A person sets furb without reading a guide | Each key can be changed by saying it, in the window, by a command and in the file, and acts within 1 s* with no restart. Each wrong value names its file, its line and what fits. With no file, furb works | uv run --no-project -p 3.14 --with taplo python -B check/settings.py --each && python3 -B check/review.py --plant off loaded && python3 -B check/review.py off loaded |
| takes-over | Each thing that the owner does with furb-land in a week works here | Each use counted in the records of his last seven days has a check that passes, and he works a day in v2 with no need of the old one | uv run -q --no-project check/uses.py --run |
| better-everywhere | It is better than furb-land on every aspect, underneath and as a product | One table measures both on each aspect: v2 wins or equals on each one, and no aspect is left out because it loses | uv run -q --no-project -p 3.14 --with pyte --with tiktoken python -B check/better.py --all |
| amazes | A person who knows other harnesses is amazed | From the install to the first useful work in 2 minutes* with no guide. Then the owner judges, and people whom he picks | owner: he judges |
| looks-right | The window is good to use | The owner accepts each new widget on images of a real session | owner: he judges |

## How the design changes

1. When a criterion fails, find the cause before a repair. A second failure with the same cause sends the decision behind it back, not the code.
2. Try the strongest other option on the criterion that failed and on each one that held. The one that holds more wins, whatever was built.
3. A probe that costs little comes before the code that rests on it, the most doubtful decision first.
4. What was believed, what showed it false and what changed goes to the end of the skill `design-<part>` that holds it, so that no
   later turn believes it again.
5. Before a part is built, take each thing in it against each event: made, changed, turned off, failed half way, copied, two at once,
   restarted, replayed, grown too big. Weigh each case that no decision answers. Large questions alone leave the gaps between them.
