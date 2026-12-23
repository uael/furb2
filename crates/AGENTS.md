# The crates and their memory

Load the skill `rust` before the first edit of any Rust. A number behind a way is its weight, and the skill `design` says how one is taken back.

## The crates

A crate is for a person who reads: each is one subject, and there are few.

| Option | Weight | Why |
|---|---|---|
| **Eight, one for each subject that a reader looks for** | 90 | The name says the subject, and the dependencies give the order in which to read them. A crate can reach only what the contract of another one offers. |
| Twelve, one for each job | 68 | Files and commands, or a door and its keys, are one subject to a reader. |
| Four by layer: core, daemon, window, program | 60 | A name such as core says nothing, and it holds five subjects. |
| One crate with the same contracts as modules | 42 | Nothing stops one module from reaching into another. |

In the order in which to read them. Each one uses only those above it. A crate with two parts has a public module for each, with a contract
of its own.

| Crate | Its subject |
|---|---|
| `furb-machine` | What furb does on the machine: files that a kill leaves whole, and commands that go on without furb |
| `furb-log` | The one truth of a session, on the disk |
| `furb-agent` | What runs an agent: its Python in a closed box, and how it goes on from a snapshot or its saved memory |
| `furb-config` | Each setting, each kit, and the texts that furb and its kits bring |
| `furb-protocol` | What a client and a session say to each other, and how a person gets in |
| `furb-session` | The loop that owns a session: who may do what in it, and what follows from each thing that happens |
| `furb-window` | What a person sees |
| `furb` | The commands of the program |

How each ring opens. Those of the trial and of the build come with these parts:

| Ring | Way out | Weight, and the strongest other |
|---|---|---|
| files and call | `files` has a type of its own for what is sought, and the session fills it from the call | 86. The calls below the files (55): files would then know what an agent says |
| config and shipped | One crate, since the texts that an agent runs on are those of the kits that the settings turn on | 84. Two crates with the places of furb below both (66) |
| config and call | `furb-config` has a type of its own for a wish to change a setting | 86. As above (55) |
| protocol and session | The name of the main agent and what a client can ask to see go to the protocol | 88. A crate for the words that both use (50) |
| session and trial | What opens a sandbox goes down to `furb-agent`, where both find it | 85. The trial inside the session (62): that crate is the largest already |
| job and build | A job is given the program of its supervisor as a value | 86. The builds below the jobs (60): a job would then know of builds |
| window and main | The window is given where its session stands as a value | 85. The places of furb in a crate below both (60) |

- One `Fault` of `furb-machine` serves each crate: words for a person, with the name of the crate that failed. Where a caller reacts, the case has a
  type of its own, as `Stopped` of `furb-agent`. A small error of its own for each crate (82) takes
  seven files more, and one type for all errors at the bottom (58) brings SQLite into each crate.
- `check/contracts.py` reads the code with tree-sitter (85). The JSON of rustdoc (55) knows each type, but only a nightly compiler writes it.

- Others have open edits in the same tree, and a warning in one of their crates ends your build. `CARGO_BUILD_WARNINGS=warn cargo build -q -p furb` builds all the same, for a try alone. Play clippy on your own crates by `-p`.
- A change over several crates: `CARGO_BUILD_WARNINGS=warn cargo clippy -p <each>` names the faults of all in one run. With warnings refused it stops at the first crate that has one, and each further run waited two minutes for its place. Once it is silent, play it as the landing does.
- One test program for each crate, `tests/suite/main.rs`, with `#![cfg(test)]` at its top so that its helpers can `unwrap`. Each file directly in `tests/` links a program of its own.

## The words of a contract

The words do not count in the bound on the lines of Rust, so that nobody saves a line by leaving out a promise. They have a bound of their own, by item.

| Option | Weight | Why |
|---|---|---|
| **A length for each item, by its kind, and two rules on what it says: `check/contracts.py`. A fresh reader at the review** | 86 | It names the one comment that is too long. A contract of 45 items may be longer than one of three. |
| One total for all crates | 62 | It says that something is too long, and not what. The last one to write pays for all before him. |
| A share of each crate | 40 | Words make up half of `furb-protocol` and an eighth of `furb-session`, and both are right: one is nearly all contract. More code would buy more words. |
| Only a reader, with no number | 58 | Nobody reads all of it at each commit. |

- The bounds stand just over what stands today, so they stop growth and ask for no rewrite. When the longest one gets shorter, lower its bound.
- `# Errors` at each function that gives a `Result` (30) would add 87 sections, and most would say that the disk can fail. The skill `rust-contracts` says when a failure needs words.

## Memory

Every allocation counts: arenas and allocators fit to each need. The aim is that our own code asks the global allocator for nothing once it runs, and `rust-memory` says how far stable Rust lets it.

| Option | Weight | Why |
|---|---|---|
| **Borrow first, then memory that fits the work. The global allocator stays under what lives as long as a session, and under the crates of others** | 88 | A borrow needs no memory at all. What is left is of two kinds: all of it ends with a step, or it comes again and again. |
| Each value in an allocator of its own | 35 | On stable `String`, `HashMap` and `Rc` take none, and neither do SQLite, serde_json and wasmtime. A message would lose some 9 of its 28 calls, for a copy of each such type in our code. |
| Another global allocator | 0 | It makes each call cheaper where the call itself should go. |

- What ends with a step of the window stands in an arena that the next step finds again. Nothing in it is freed alone.
- Its lists are those of `bumpalo` itself (86). An allocator of our own under the `Vec` of std (50) needs `unsafe`, and gives nothing more here.
- The work of the loop of a session takes a place that is free, so work that comes again takes no new memory.
- A row of the log goes from the page of SQLite into the bytes for the client. The answer of an agent is read where it stands in its memory, and
  a file that holds a memory is mapped into it.
- A test counts each call of the global allocator, also those of the crates, and holds it to a bound from both sides (90): more than three
  calls under the bound fail too, since a needless copy would pass there. A bound from above alone (55) lets the count grow back.

The bounds stand in the tests: `MESSAGE` and `CALL` in `crates/furb-session/src/host/counts.rs`, and `KEY` in `crates/furb-window/src/window/counts.rs`. Two in
three calls of a message, and nearly each one of a key, are in the crates of others, so our own code has the smaller part to win.

- The second copy of what a person says takes 8 of the calls of a message. Each time that another program runs in an agent, the kernel tells the host its
  name for two calls, so what the kernel hangs on a task runs in the context of that task.
- An open is told and has no bound (74): tens of thousands of calls, nearly all to read the settings and the kits. That number moves with each
  setting, so a bound (52) would fail for changes that waste nothing.
- `cargo xtask check counts` holds each path to its bound, and `cargo xtask check counts:key` tells also the lines that take the most for a key. It is
  a check of its own (85), since a kit or the engine moves a count as well, and the tests of the crates run only when Rust changed (60).
- A round of a message waits for the answer to its own line. To wait for any entry made the count 21 or 24 by chance.
