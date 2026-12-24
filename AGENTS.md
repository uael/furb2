# furb v2

A harness in which each reply of a model is a Python program that runs at once, in a session that people and models share.

| Folder | What it is |
|---|---|
| `crates/` | the daemon and what it stands on. The contract of a crate is its `lib.rs`. Three folders in it ship as text, so their change needs no build |
| `crates/furb-agent/text/` | what each model reads: the engine, which is also the code that runs, and the instructions. furb sends both, so neither is a note |
| `crates/furb-agent/interpreter/` | the kernel and the Python in WebAssembly that run that code |
| `crates/furb-window/widgets/` | each widget, in Python that Rust draws |
| `kits/<name>/` | all of one power: `agent.py`, `check.py`, and when it needs them `window.py`, `skills/` and a program. The core names no kit |
| `docs/` | what a person can do with furb, in the order in which it is wanted, and where furb goes |
| `xtask/` | for who works on furb: the proofs in `xtask/check/`, which `cargo xtask check --list` names, and the benchmark in `xtask/bench/` |
| `.agents/skills/` | how each part is decided and made |

## How to work here

- What one folder needs stands in its `AGENTS.md`: its invariants, its traps, how it is tested, its decisions. furb names it at your first look there, and brings it with your first change, together with those of the folders above. Read it before you judge what is there. In another harness, read it yourself. What is private or under way there stands in `AGENTS.local.md` beside it, which git ignores and its owner alone writes.
- A number behind a way in a text of this repository is its weight, and the skill `design` says how one is taken back.
- A craft or a procedure stands in a skill. Load the one whose description fits before the first edit, and `design` when you decide something. `$name` in a message loads one in furb, and `.claude/skills` holds them for Claude Code.

| You want to | Do | It takes |
|---|---|---|
| use furb as it stands | `target/ready/furb`, the newest that landed, with the texts that landed with it. `FURB_ROOT=$PWD target/ready/furb` takes the texts of your tree, and `cargo xtask run` its Rust too | none, or a build |
| know what is wanted next in your part, and what holds | `cargo xtask stories --open <folder>` | 1 s |
| see what an agent reads of a kit | `cargo xtask kit NAME --play "<program>" "/<command>"` | 2 s, no build |
| ask the real program a question | `cargo xtask probe <file>`, with a function in it for each question | seconds, no build |
| know what a session did, and what it waits for | `cargo xtask log <its folder>` | 1 s |
| know what broke here before, and what holds it now | `cargo xtask lessons <file or word>` | 1 s |
| look at the window | `cargo xtask eye`, which says its words | 5 s |
| prove your change | `cargo xtask try <your paths> -- <command>`, on main with your files alone, so no open edit of another breaks it. The command is a check of your part, as the skill `testing` names them, such as `cargo xtask check walks window:mouse`. With no name it plays all that differs from main, the open edits of others too | 1 to 15 s |
| bring it into main | `cargo xtask land '<title>' <path>..`. It commits these paths alone, waits for their build, and moves `target/ready` once that build held real sessions. All other checks run on main after it | 10 to 60 s |

- All work in one tree, and each part has an expert: `.furb/furb.toml` names them. The skill `team` says how they work, and `coordinate` what is so here: load it before you land, build beside others or open a worktree.
- What a person says of the product becomes a line of `docs/stories.toml` or a rule in its place, in the same hour. No list keeps his words: `docs/AGENTS.md` says how.
- Everyone waits for `cargo xtask check` at each step, so make it faster before you add to it.
- The first check in a clone puts two hooks in place: one refuses a commit by hand on `main`, the other pushes each commit to `origin` and tells what it broke. Both let each commit in a copy for a try through at once, whose `origin` is none or a folder, so nothing ever skips a hook.
- What a person or a kit sets is TOML: one `furb.toml` of the user, one of a project, `kit.toml` of a kit.
- **Where a lesson or a rule of this repository goes**: to the first of these that can hold it, and there once. A type or a check. A comment beside the code. The `AGENTS.md` of the folder, for what only the work in that folder needs: here such a file does load where it applies, since furb names it at the first look there and brings it with the first change. A skill, for what several folders need. This file, for what each task needs. Any other Markdown comes back to nobody after a compaction.
- This repository is written for strangers: no name, path, account or word of a person.

## What must hold

These criteria judge furb v2. The design does not: it may change at any time, also as a whole.
Only the owner moves a criterion. A bound marked * is a proposal of the agent, and any other comes from the words of the owner.

Each check goes through what a person or a program can reach from outside: the command `furb`, its socket and its files. So the same checks
judge any other design. A check has a control that must fail, and says that it saw it. `xtask/check/criteria.toml` holds the measure and the bound of each, and the command that judges it: read it there before you design against one.

| Id | What must hold |
|---|---|
| survive-kill | furb can be killed at any moment and nothing is lost or done twice |
| survive-build | A session never stops, and it always runs the newest build |
| open-fast | A session opens fast, whatever its past |
| no-lost-word | What a person sent is there once |
| never-silent | Nothing stands still without saying why |
| runs-alone | Work goes on for a night with nobody there |
| no-drift | The same events give the same session |
| small-text | A model reads little before it starts, and no useful power is ever cut for that |
| cached | What was read is not paid again |
| cheaper | v2 does the same work for fewer tokens |
| self-aware | A model understands what runs it |
| extend-window | A person changes his own window from inside furb |
| like-pi | A kit can do with the window what an extension of Pi can |
| core-alone | furb works without its built-in kits, since the core knows none of them |
| same-power | Everything that a person can do an agent can do, and the other way round |
| no-privilege | Nothing that comes with furb has a power that a stranger lacks |
| many-people | Several people work in one session from the start |
| builds-itself | v2 is built in v2 |
| improves-itself | A fault of a session becomes a repair of furb |
| lands-fast | A feature lands in seconds |
| one-check | One command says whether a change is right |
| small-code | One person can read it all |
| no-old-fault | No mistake of furb-land comes back |
| good-parts | What was good is not lost |
| config-easy | A person sets furb without reading a guide |
| takes-over | Each thing that the owner does with furb-land in a week works here |
| better-everywhere | It is better than furb-land on every aspect, underneath and as a product |
| amazes | A person who knows other harnesses is amazed |
| looks-right | The window is good to use |

## How the design changes

1. When a criterion fails, find the cause before a repair. A second failure with the same cause sends the decision behind it back, not the code.
2. Try the strongest other option on the criterion that failed and on each one that held. The one that holds more wins, whatever was built.
3. A probe that costs little comes before the code that rests on it, the most doubtful decision first.
4. What was believed and what showed it false goes into the text that held the decision, as the skill `design` says, so that no later turn believes it again.
5. Before a part is built, take each thing in it against each event that the skill `design` lists, and weigh each case that no decision answers.
