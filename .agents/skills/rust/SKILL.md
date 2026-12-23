---
name: rust
description: Use before you write, change or review Rust.
---

# Rust

`Cargo.toml`, `clippy.toml` and `.cargo/config.toml` hold each rule that a machine can hold: each warning fails `cargo clippy --workspace --all-targets`.
When a lint is wrong in one place, put `#[expect(<lint>, reason = "<why it is safe here>")]` on the smallest item.
Never pass a lint by another spelling: `drop(result)`, `_ = result` and `let _kept = result` hide an error as `let _ = result` does.

## Leave no place for a class of defects

Think in classes, not in single defects. For each class that the code can have, take the first step that can hold it.
1. **No place.** The code where it could stand does not exist: one truth in place of two, one thread in place of locks, a crate feature left off. The core is a `#![no_std]` crate with `alloc` and no `extern crate std`, so it cannot name a file, a clock or a thread.
2. **A type.** The wrong state has no value: an enum of the cases, never flags and `Option`s that must agree. A private field and one constructor guard the rest, in a module of their own, since all code of a module reaches its private fields.
3. **Ownership.** The wrong order or author does not compile: a step returns a token that only it can make, and the next step consumes it. As `log.start(name)?` stores the fact and gives the `Start` that `launch(start)` takes. The token carries the data that it permits, so nobody pairs it with other data. Mark it `#[must_use]`, since `log.start(name)?;` drops it in silence.
4. **One door.** One function parses what enters, from a file, a peer or a person, into a type that needs no second check.
5. **A proof on the pure core**: each state up to a bound, as the skill `testing` says.
6. **A run of the real program** with real kills, after the landing.

Plant the wrong form once, and read that it is refused for the reason that you meant. Say which classes stay possible.
When two designs come close, take the one that leaves fewer classes possible.
Go one step down when the type costs its readers more than the defect: no brand by lifetime, no type parameter for a state that is stored or chosen at run time, no newtype for a value with no rule.

## State

- What must survive a restart is data in the store. The locals of a task die with the process, so they hold only what can be made again.
- One pure function computes what comes next from that data. The core takes facts, input and time as values and returns what to do.
- Each fact has one home. Compute what follows from it: a stored copy drifts.
- Each value has one owner, which lends `&mut` or answers messages. When two parts need it, split its fields or move the decision to the owner.
- One function changes the state. The core declares the store as a trait, and a small module makes a `Stored` from each fact that the store took. Only a `Stored` changes the state, so memory never runs ahead of the disk.
- An order and its effect are two facts: a cancel is stored when it is asked, and the end when the process has ended. Until then the job holds its place.

## Types

- `match` names each case, so a new case fails to compile where nobody handles it. An enum that another crate can grow, as `io::ErrorKind`, takes `if` or `matches!`. Destructure a struct whole where each field counts, as in an encoder or `PartialEq`.
- Two arguments of one type that can be swapped take types of their own, or one struct with named fields.
- An enum holds a closed set. A trait is for cases that others add. `dyn` is only for a stored value whose type has no name.
- Take `&str`, `&Path` and `&[T]` for what you read, and the value for what you keep. A generic needs two types that call it.
- `From` never fails and never guesses: a conversion with a fallback is `TryFrom`.
- A number from outside takes `checked_` or `saturating_` operations: an overflow panics in release too.
- Compare a length that a guest or a peer gives with a bound before you take memory for it. Fuel does not count the work of a host function, so bound that work too ([source](https://github.com/pinguxx/skills/blob/d2f49dd9e8dc379ef910e421cc7e898ad01d7632/skills/rust-wasm-sandbox/SKILL.md), no license, so copy none of its text).

## Errors

- What input, a file, a process or a peer can cause is an error value. A broken rule of this code is a bug: `assert!` it before the wrong state is stored or sent, and never put a default in its place. The owner of the task reports the panic, and other work goes on. A `Drop` never panics, since a second panic ends the whole process.
- An error enum, by `thiserror`, has one case for each reaction of a caller. The rest is one case with the operation, its path or id, and the source: `io::Error` alone names no path.
- When the code goes on after an error, it logs the error and what happens instead.

## Shape

- The function that decides holds the branches. Its helpers compute and do not ask which mode the caller is in.
- Inline a function with one caller, unless its name spares the reader its body.
- A module reads from the top: public types, public functions, then each helper below its first caller. Each item is as private as it can be and has one path.
- A doc comment says what the signature cannot: the rule, what comes first, what an error means. It restates no code and tells no history.
- Look in `std` before you add a crate or a helper. Stable by now: `File::try_lock`, `io::pipe`, `mem::DropGuard`, `cfg_select!`, `fmt::from_fn` (it builds a text with `write!` and `?`), `assert_matches!`, `get_disjoint_mut` of slices and `HashMap`, `extract_if` of `Vec` and maps, `str::floor_char_boundary`, `Path::with_added_extension`, async closures, `let` chains, `if let` guards, and `Allocator`.
- Before `unsafe`, look for a safe call in `std` or `rustix`. A `// SAFETY:` comment proves each precondition of the operation, not its purpose.
