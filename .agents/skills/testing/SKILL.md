---
name: testing
description: Use before you write, change or delete a test, or choose what proves a change.
---

# Tests

A test protects a rule that a caller can see, through the public API. It stands when all the code behind it is written again.
Before you add one, name the rule, the fault that breaks it, and why no type, lint or other test holds it.
A type that refuses the wrong use needs no test. When its refusal must stay, write it as a `compile_fail` doc test beside a twin that compiles and differs in that one place, since stable Rust does not check the code of the error. `cargo test --doc` runs it, and nextest does not.
A test of a race asserts that the race came, as "a stop stood in the log and no mark in the folder at the kill", and fails with "this proves nothing" when it did not.
To hold a program at a read, let the file be a named pipe with a second hard link: an open of the link with `O_NONBLOCK` holds once the reader waits, and what you write there is what it reads.
While you change Rust, the window or a case, run `cargo xtask check lint window:<scenario>,<scenario>! breaks:<case>`, all in one: it builds first and runs no case when the build fails. After a build joined to its checks by `;` had failed, eight scenarios ran on the program before the change, and each held.
`python3 check/breaks.py --broke <revision> <case>` plays a case on an older build, and fails when the case holds there. A case that breaks prints the last rows of its log.
A fault that a session met gets a file of its own, `check/cases/<name>.py`, with one function of that name, so two branches never edit one list. Then name it in `check/lessons.toml` by its cause.
`python3 check/accept.py --broke <revision> <criterion>` does the same with the check of a criterion.
After a change of the engine, the kernel or a kit, run `check/orders.py 3000 <four new seeds>` once, which plays them at the same time. `cargo xtask check` plays the same 600 walks each time: on a main that it had passed, each of four other seeds broke a law. `check/orders.py --walk <number> <seed>` tells the walk that broke, each event with its calls, and `'--see=me.used'` what that is after each. A seed gives the same walk again only with the hash seed of the interpreter, which `orders.py` sets: in each process of Python a set of texts has another order.
To prove a repair on the session that broke, copy its home and its room into the folders of a `Session` of `check/kills.py` and start the daemon there: a script stands in place of the model, and the log says whether the session goes on.
See it fail for that fault before you trust it: `CARGO_BUILD_WARNINGS=warn` lets a fault that also warns reach the test. A test of a fix fails on the code before the fix.
A check of a judge plays the good case first and ends when it is refused: a setup that is broken refuses each bad case too, so those refusals prove nothing.
Before a check leaves out a part of what a program says, look whether furb leaves it out too: the try of the kit claude dropped each line `note: `, and furb took those lines for the reason of the fault.

## The pure core: try them all

- Enumerate in place of examples: each order of calls up to a bound, with the store failing at each place, then a new process on what the store holds.
- Compare the new process with the live one, and state the rule: at most once, nothing told is lost, the same state after a replay.
- Choose the largest bound that runs in under a second.

## The rest

- An expected value is one literal from the rule, never computed as the code computes it. Compare whole values with `assert_eq!`.
- Time is a value that the test gives, as `Sandbox::step` takes it. `compio` has no paused clock, so what waits for real time or a process runs on the real one, in `Runtime::new().unwrap().block_on(...)`. A test awaits the event, never a sleep.
- Fake only what is outside, such as a model, the network or a disk that fails, with the order and the errors of the real one.
- A case that needs a text that furb itself writes, such as an ask as a model reads it, takes its form from the file that writes it, as `kits/acp/try.py` does from `text/engine.py`.
- A script that a kit gives to `bash` plays in its `try.py` as furb runs a command: `bash -o pipefail -c`. Under `sh -c` a `grep` that found nothing hid in a pipe, each case held, and in furb each going back lost its files.
- A change of `text/`, `interpreter/kernel.py` or `kits/` needs no build: play its cases before it lands, with `FURB` and `FURB_BIN` as `target/ready/furb` of the main folder and `FURB_ROOT` as your tree, as `check/breaks.py back`, `check/window.py rewinds`.
- In a tree that others write in, a case of `check/window.py` reads their open changes too. When it fails, play it on a copy of `git archive main` with your files over it, before you look for the cause in your kit.
- Each test owns its folder and ends its processes.
- One test program for each crate, `tests/suite/main.rs`, with `#![cfg(test)]` at its top so that its helpers can `unwrap` too. Each file directly in `tests/` links a program of its own.
- A few runs start the real program and kill it at random moments, also between two builds. They print their seed, and run in the background after the landing.
- A check that runs other checks says each result as it ends, and gives each its own limit: one that gathered them was silent for 20 minutes, and no one could say which stood still.
- A kill leaves what the kernel still holds, so it proves nothing on a loss of power. Name that gap, or drop the writes that were not synced.
- A random kill seldom meets a short window. Name each place between a store and its effect, and stop the process there.
- A run of random faults counts what each kind of fault met, and fails when it never met one. That rule must act at the size that the check really runs.
- Before you look for the cause of a failing order, make it small: take events out one at a time while the same law still breaks.
- What leaves furb is a result as much as what stays in it: a law compares each word of a call with the state that it stands for. The walks held the past of an agent right and never looked at the turns with which a reply was asked, so a model was asked with a past that it had forgotten.
- A law follows a thing to the end of all that it started, not to the end of its own event. A command woke no model at its event, and the end of what it had left to run did.
- Let two hold one thing in the random orders, then stop one: where each call has one that awaits it, no order shows what a stop takes from others.
- A program that raises breaks no law of `check/orders.py`: 200 walks held while each verb of a new kit raised. Give each verb a scene in the `check.py` of its kit that asserts what it changed. `check/orders.py <words of its name>` plays that scene alone and tells all that the agent read.
- Give each planted fault a scene. The walks change with each new kit, program or event, so a fault that they alone see is missed one day by chance: this stopped the landing of a kit twice.
- A walk that breaks after your change may break on main too, since each new kit moves all walks. Before you look for the cause in your change, play the same seeds on a copy of `git archive main check kits text interpreter`. Merge main first: twice in one hour the repair stood there already.
- The planted faults of `check/orders.py` cost far more than its walks, so they play once on main after each landing, as the check `plants`. When you change that file or add a planted fault, play yours before it lands: `uv run --no-project check/orders.py 600 1 <words of its name>`.
- A sign that several things can cause, such as the sound of work, counts only while the one thing that the case names runs: hold that one until the case makes a file, as `works` in `kits/voice/try.py` does, and count from there. With a sleep in that place, the commands of another kit made the sound on a busy machine, and a planted fault passed.
- To show what a program does when who it talks with is gone, stop it with `SIGSTOP`, send, close, and let it go on with `SIGCONT`, as `cut` in `kits/voice/try.py` does. Without that stop, chance chose what it found, and a planted fault was seen in 1 of 3 runs. Play a new planted fault five times before you trust that its case sees it.
- A planted fault names the law that must see it. A crash, or another law that breaks, proves nothing on that law.
- A `try.py` runs its cases and its planted faults at once, each with a process, a server, a port and a folder of its own, and leaves no process behind.
- A call that never ended has no exit code. Name the code that you expect, as `code != 0`: `if code` takes the `None` of a timeout for a good end.
- The bound of a call is one that a busy machine never meets, such as 60 s for a session that begins. A bound close to the usual time breaks the check under load, and says nothing of furb. To prove that something does not wait for a limit, such as a quiet of 1.8 s, set that limit to a minute in the check, and never count tenths of a second.
- A test that fails sometimes is a defect. Look for the race in the product first.
- Delete a test that breaks when behavior stays, or that proves a rule again. Name what still holds the rule.
- A line of `text/` or of a kit stands elsewhere word for word: `check/aware.toml` quotes the texts, and the planted faults of `check/orders.py` and `check/window.py` replace lines of them. When you change such a line, search for it in `check/`, and play `awarely` and your planted faults.
- To say that a part is gone from a window, name words that this part alone shows. A scenario that looked for "waits for", which a row of the room says too, failed on a good main.
- To play a command of a kit on the real program with no model, give furb a home of its own: `FURB_HOME=<folder>/h furb say '/page <address>'` in `<folder>/w`, with `[kits.web]` and `on = true` in `h/furb.toml`. Its host goes on after that, so end it.
- A program of a kit runs on the `python3` of the person, which is 3.9 on macOS. Play its `try.py` with `/usr/bin/python3` too: that one refused a page that had moved for good, and 3.14 followed it.

## Sources

Facts taken in our own words, with no text copied. A copy of their text must keep their notice.

- [shenli/distributed-system-testing](https://github.com/shenli/distributed-system-testing/blob/bd60bf10c82fe1c2ff70dc04d0a91039920f961c/skills/executing-distributed-system-tests/SKILL.md), MIT: loss of power, faults that met nothing, small cases.
- [theimpostor/distributed-system-testing](https://github.com/theimpostor/distributed-system-testing/blob/0e85a76d184953ed8ba5afdf07e42bb3be034a97/skills/designing-distributed-system-tests/SKILL.md), MIT: the window between a store and its effect.
- [antithesishq/antithesis-skills](https://github.com/antithesishq/antithesis-skills/blob/e69e5722f9e860d7bdd7314c7e5de130e462b76d/antithesis-mutation-testing/SKILL.md), Apache-2.0: the law that a planted fault names.
