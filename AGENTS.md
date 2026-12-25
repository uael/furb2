# furb v2

A harness in which each reply of a model is a Python program that runs at once, in a session that people and models share.

| Folder | What it is |
|---|---|
| `crates/` | the daemon and what it stands on. The contract of a crate is its `lib.rs`. Its three folders of text need no build |
| `crates/furb-agent/text/` | what each model reads: the engine, which is also the code that runs, and the instructions. furb sends both, so neither is a note |
| `crates/furb-agent/interpreter/` | the kernel and the Python in WebAssembly that run that code |
| `crates/furb-window/widgets/` | each widget, in Python that Rust draws |
| `kits/<name>/` | all of one power: `agent.py`, `check.py`, and when it needs them `window.py`, `skills/` and a program. The core names no kit |
| `clients/` | one file for each of Python, TypeScript and Rust, which a person copies beside his program to drive furb |
| `docs/` | what a person can do with furb, in the order in which it is wanted, and where furb goes |
| `xtask/` | for who works on furb: the proofs in `check/`, named by `cargo xtask check --list`, and `bench/` |
| `.agents/skills/` | how each part is decided and made |

## How to work here

- What one folder needs stands in its `AGENTS.md`: its invariants, its traps, how it is tested, its decisions. furb names it at your first look there, and brings it with your first change. Those of the folders between it only names: read them before a change that is more than small, and the one of a folder before you judge what is there. In another harness, read it yourself. What is private or under way there stands in `AGENTS.local.md` beside it, which git ignores and its owner alone writes.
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
| bring it into main | `cargo xtask land '<title>' <path>..`. It commits these paths alone and moves main once its Rust builds. `target/ready` follows once in 30 minutes, when main held real sessions, and at once by `--now '<what a person cannot do without it>'`. The whole suite plays at GitHub after it, and a red check goes to who broke it | 10 to 60 s |

- All work in one tree, and each part has an expert: `.furb/furb.toml` names them. The skill `team` says how they work, and `coordinate` what is so here: load it before you land or build beside others.
- What a person says of the product becomes a line of `docs/stories.toml` or a rule in its place, in the same hour. No list keeps his words: `docs/AGENTS.md` says how.
- Everyone waits for `cargo xtask check` at each step, so make it faster before you add to it.
- The first check in a clone puts two hooks in place: one refuses a commit by hand on `main`, the other pushes each commit to `origin` and tells what it broke. Both let each commit in a copy for a try through at once, whose `origin` is none or a folder, so nothing ever skips a hook.
- What a person or a kit sets is TOML: one `furb.toml` of the user, one of a project, `kit.toml` of a kit.
- **Where a lesson or a rule of this repository goes**: to the first of these that can hold it, and there once. A type or a check. A comment beside the code. The `AGENTS.md` of the folder, for what only the work in that folder needs: here such a file does load where it applies, since furb names it at the first look there and brings it with the first change. A skill, for what several folders need. This file, for what each task needs. Any other Markdown comes back to nobody after a compaction.
- This repository is written for strangers: no name, path, account or word of a person.

## What must hold

The criteria judge furb, and the design does not: it may change at any time, also as a whole. `xtask/check/criteria.toml` holds each one with its bound and the command that judges it. Read it before you design. Only the owner moves a criterion.
