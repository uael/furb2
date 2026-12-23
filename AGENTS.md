# furb v2

A harness in which each reply of a model is a Python program that runs at once, in a session that people and models share.

- `text/` is what each model reads: the engine, which is also the code that runs, and the instructions. furb sends both, so neither is a note.
- `interpreter/` is what runs that code. A model never reads it.
- `window/window.py` is each widget of the window, in Python that Rust draws.
- `kits/<name>/` holds all of one kit: `agent.py`, `check.py`, and when it needs them `window.py`, `skills/` and a program. The core names no
  kit and works without any.
- `cargo xtask` is the one door for who works on furb: `check` is the only way to test. It proves what you changed and skips what held on the same files, and each change waits for it, so make it faster before you add to it, `land` is the one way into
  main and waits for a build alone, `land --after` plays each check there, and `run`, `bench`, `new kit NAME` and `release` do what they say. A check is one file with a head that says what it needs: no list names it.
- `check/` proves it: `orders.py` plays random orders of events, `breaks.py` plays each order that once broke it on the real program, `apart.py` finds a kit named in the core, `size.py` counts the Rust that ships and what a model
  reads, `usage.py` proves what each command of furb says of itself, `far.py` reaches a session on another machine through a real sshd in Docker, `ready.py` does one real task in the window on Sonnet through three kills, `log.py` tells what a session did and what it waits for,
  `land.py --look` says which branches wait and where they conflict, `accept.py` runs the check of each criterion below and keeps what it saw as a proof of
  that tree, `accept.py --ready` says which are proved, `review.py` plays the faults that a review found, and `night.py` lets
  work go on alone through limits, a lost network, hung replies and kills, in hours that are compressed.
- `uv run --no-project -p 3.14 python -B check/lessons.py <file or word>` (`python3` of macOS is 3.9 and lacks `tomllib`), before you change a file or repair a fault: which mistakes of furb-land it could bring back, by cause, and the
  laws that hold them off (`check/lessons.toml`). A fault that shows gets its cause, its law and the case that saw it there.
- Load a skill of `.agents/skills` before the first edit that it is for:
  - `design` for any part that you design, change or judge. It names the skill `design-<part>` that holds each decision on it with its weights, and what proved false.
  - `rust` for any Rust, and `rust-io` too when it awaits, starts a process or writes a file. `sqlite` for the log of an agent.
  - `window` for what a person sees or does there.
  - `testing` for a test or the proof of a change, `measure` before you say that something is fast, small or unused, `review` before a change lands.
- Load the skill `coordinate` before you begin an agent, a branch or a worktree: each folder has one owner, and all work in one tree.
- Everything that a person or a kit sets is TOML: one `furb.toml` of the user, one of a project, `kit.toml` of a kit, and each lock file.
- What an agent must know stands in this file, in a skill or in a check. Write no other Markdown: nothing loads it after a compaction.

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
