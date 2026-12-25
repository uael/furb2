# xtask: the door for who works on furb

Load the skill `dx` before you make a tool here faster or add one, `testing` before you change what a check proves, and `design-work` for what was decided and why.

## The loop is the product

What counts is the time from a saved file to the verdict of `cargo xtask check`. `cargo xtask bench loop` tells it for each kind of file, with the load beside it and the check that all waited for.

| Changed | On 23 December 2026, before | After, on a busier machine | Bound |
|---|---|---|---|
| nothing | 60.0 s | 0.5 s | 1 s |
| Markdown | 65.7 s | 0.8 s | 2 s |
| a text for the model | 59.9 s | 11.5 s | 10 s |
| a kit | 61.1 s | 9.1 s | 10 s |
| a crate on which nothing stands | 62.0 s | 7.2 s | 10 s |
| a crate on which all stand | 70.1 s | 10.1 s | 15 s |

- **Where the time went.** One check waited 59 s for looks at files that come twice a second, since its client left unread bytes in a socket, and took 6 s of processor. When the seconds of a check are far above those of its processor, it waits for something: find what.
- **On this machine the bound is the processor, and then the files that are written.** At a load of 150 one second of it takes 16 s by the clock: a look of 2 s in each landing was 40 s of waiting. A folder of 661 copies, written and deleted, took 60 s with 5 of processor, and links to the folders 5 s. So count `cpu` beside the clock for each step of what all wait for, and keep what was read of a file under the hash of its text, as `idle()` of `xtask/check/names.py`.
- **No command of xtask takes more than 60 s.** One that does is a defect: it is split, made faster or stopped, and nobody gives it more time. A bound for each part is none for the whole: 52 checks, each inside of its own, held the machine for 91 minutes.
- **A check has 60 s by the clock and 6 GB**. Past one of them it is stopped, as red, and says where it stood, what it used and whose it is. `MOST` and `BIG` in `xtask/check/all.py` are these numbers, and no list lets a check take longer: `split` in its head plays it as several. Any other tool of `cargo xtask` ends after 60 s too and says where it stood, but for a landing, a release and a bench.
- **What costs the most now.** For a text and a kit, the random orders and `commands`, some 9 s. For Rust, the link of the tests and of `furb`.
- **A slow check can show a slow product.** Profile it before you play less of it: a quarter of `walks` was the signature of each verb, read anew at each event, and the engine did the same for each agent.
- Beside these keep the time of the last landings, by `uv run -q --no-project xtask/check/landed.py`, and how often a check at GitHub fails once and then holds alone. `python3 xtask/check/steady.py` plays the whole check many times, at rest and under load.

## What stands where

- `src/main.rs` reads the words with clap, one variant for each task, and a task starts one program. What a task does stands in that program: in `xtask/check/` for a proof or a landing.
- **Tasks that other doors have and this one refuses**, looked at on 23 December 2026. `fmt`: nobody formats this code, as `rustfmt.toml` says. A lint for Linux and Windows on a Mac: one line of the crates names a system, and `whole.yml` lints on Linux. A limit scaled by the speed of a probe: 30 s by the clock, with whose check it is, teaches more. A watcher that ends the largest process while memory is short: the places hold commands back before that. `clean`: what a check leaves goes by itself. The proof of packed crates and of links for a registry comes with the first crate that is published.
- A release is built and proved at GitHub alone, by `.github/workflows/release.yml`: `cargo xtask release [COMMIT]` begins that run or finds it, brings its files into `target/dist` and compares each sha256. The sources are those of the commit, and the scripts those of `main`, so a change of `dist.py` is proved by a run after its landing, on any commit.
- What a machine of GitHub lacks, and why a check is red there alone: `.github/AGENTS.md`.
- A new check needs no line here. A new task needs a variant and one function, and its first doc comment is its help.
- `.cargo/config.toml` builds the door into `target/door`, so that it starts while a build runs.
- `xtask/check/all.py` chooses what runs. Its laws stand in `xtask/check/door.py`: change both together, since a runner that skips too much says that all holds.

## How a tool is changed

1. Take what costs most over a day: seconds of a run times runs, from `target/xtask/*.log` and what `cargo xtask check` prints at the end of each line.
2. Play the new one beside the old one on the same tree: the same verdicts, on a right tree and with a planted fault. The old one plays by `cargo xtask try HEAD -- <command>`.
3. Put the numbers of before and after, with the load, into the table above or into `design-work`.
4. A program that others wait in keeps the text with which it began: after a new `land.py` landed, seven older landings still moved `target/ready` by the rule of before. List them by `ps`, and hold the lock of that rule until they ended.
5. A draft made from another draft that landed meanwhile is refused, as one that undoes what came between. Merge each file by `git merge-file -p MINE THE-FIRST-DRAFT MAIN` into a new folder.
