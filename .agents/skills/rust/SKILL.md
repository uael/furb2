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
1. **No place.** The code where it could stand does not exist: one truth in place of two, one thread in place of locks, a crate feature left off. The interpreter reaches no clock, chance or file of the machine: its linker gives it the time of the event, numbers drawn from its row, and the texts of the library.
2. **A type.** The wrong state has no value: an enum of the cases, never flags and `Option`s that must agree. A private field and one constructor guard the rest, in a module of their own, since all code of a module reaches its private fields.
3. **Ownership.** The wrong order or author does not compile: a step returns a token that only it can make, and the next step consumes it. As `Log::record` commits the calls of a step and gives an `Open` for each one that the world must end, and `Session::start` takes it by value. The token carries the data that it permits, so nobody pairs it with other data. Give it private fields, so nobody else makes it, and `#[must_use]`, since a call that ends in `?;` drops it in silence.
4. **One door.** One function parses what enters, from a file, a peer or a person, into a type that needs no second check.
5. **A proof with no process, disk or clock**: many orders of events, as `check/orders.py` plays them on the text that an agent runs.
6. **A run of the real program** with real kills: `check/kills.py` at random moments, `check/breaks.py` for each order that once broke it.

Plant the wrong form once, and read that it is refused for the reason that you meant. Say which classes stay possible.
When two designs come close, take the one that leaves fewer classes possible.
Go one step down when the type costs its readers more than the defect: no brand by lifetime, no type parameter for a state that is stored or chosen at run time, no newtype for a value with no rule.

## State

- What must survive a restart is data in the store. The locals of a future die with the process, so they hold only what can be made again.
- What comes next is computed from values: `Sandbox::step` takes the event, its row and the time, and returns the calls. Only one function of the session reads the clock.
- Each fact has one home. Compute what follows from it: a stored copy drifts.
- Each value has one owner, which lends `&mut`. When two parts need it, split its fields or move the decision to the owner.
- The log comes first: `Session::stepped` commits an event with its calls, and only then changes the session and starts what they ask. So the session never runs ahead of the disk.
- An order and its effect are two facts: a stop is stored when it is asked, and the call stays open until its job has ended.

## Types

- `match` names each case, so a new case fails to compile where nobody handles it. An enum that another crate can grow, as `io::ErrorKind`, takes `if` or `matches!`. Destructure a struct whole where each field counts, as in an encoder or `PartialEq`.
- Two arguments of one type that can be swapped take types of their own, or one struct with named fields.
- An enum holds a closed set. A trait is for cases that others add. `dyn` is only for a value whose type has no name, or where a crate asks for it.
- Take `&str`, `&Path` and `&[T]` for what you read, and the value for what you keep. A generic needs two types that call it.
- `From` never fails and never guesses: a conversion with a fallback is `TryFrom`.
- A number from outside takes `checked_` or `saturating_` operations: an overflow panics in release too.
- Compare a length that an interpreter or a peer gives with a bound before you take memory for it. Fuel does not count the work of a host function, so bound that work too ([source](https://github.com/pinguxx/skills/blob/d2f49dd9e8dc379ef910e421cc7e898ad01d7632/skills/rust-wasm-sandbox/SKILL.md), no license, so copy none of its text).

## Errors

- What input, a file, a process or a peer can cause is an error value. A broken rule of this code is a bug: `assert!` it before the wrong state is stored or sent, and never put a default in its place. A panic in `spawn_blocking` comes back as an error, and other work goes on. A panic on the loop ends the daemon, and the next one goes on from the log. A `Drop` never panics, since a second panic ends the whole process.
- An error that a caller only tells is the one `furb_machine::Fault`, a text for a person. `Fault::at(path)` puts the path before it, since `io::Error` alone names none. Where a caller reacts in more than one way, an enum has one case for each reaction, as `furb_agent::Stopped`.
- When the code goes on after an error, it logs the error and what happens instead.

## Crates and their contracts

A person reads this code, not only an agent. He opens a crate at its `lib.rs`, and knows from there what it does and how to use it.
- A crate has one job, which its name says. Cut where a reader would need two subjects at once, never by size alone.
- The crates depend on each other in one direction, so there is an order in which to read them. When two need each other, the type that they share belongs to the lower one.
- `lib.rs` is the contract. Each public type, function and trait stands there itself, in reading order, as in a C header. No `pub use` brings one from another module of the crate, since the reader would have to follow it. A type of a lower crate that stands in its signatures, as `Fault`, it passes on. A public module is a contract too, in its own file.
- A public function only calls the function of a private module that does the work. A body that reads one field or builds one value stays: it already reads as a header.
- The private module is a child of the contract, so it reaches the private fields of a contract type. Never widen a field for it.
- The contract holds all that a caller must know, once: what a thing is for, its rules, what comes first, what an error means, with a link to each item that it names. What only its maker must know stands in the private module.
- Write it for a person: first what it is for, then how it behaves, with one word for one thing, and a real example where the signature leaves a doubt.
- What no other crate uses is not public.
- A module becomes a crate with its file as it stands, so that git follows it and an open branch still merges: the contract holds the type as `pub struct Config(config::Config)`, and each of its methods calls the one of the same name in there. A type with public fields cannot be wrapped so: give its private methods names of their own, and never turn them into free functions, which moves each line and loses the file for git. `check/contracts.py --uses <file>` tells what a module must offer.
- `check/contracts.py` holds the rules on `pub`, on `pub use`, on bodies and on unused items, and `cargo xtask check docs` each link and example. Whether a person understands the text, only a fresh reader shows: give one the `lib.rs` alone, and ask what a user would ask.

```rust
//! Commands that outlive the daemon that started them.
//!
//! A job is a folder, and a supervisor of its own runs it.

mod supervisor;

/// Asks the job in `folder` to stop. It stays open until [`run`] gives its end.
pub fn stop(folder: &Path) -> io::Result<()> {
    supervisor::stop(folder)
}
```

## Shape

- The function that decides holds the branches. Its helpers compute and do not ask which mode the caller is in.
- Inline a function with one caller, unless its name spares the reader its body or a contract calls it.
- A module reads from the top: public types, public functions, then each helper below its first caller. Each item is as private as it can be and has one path.
- A doc comment says what the signature cannot: the rule, what comes first, what an error means. It restates no code and tells no history.
- Look in `std` before you add a crate or a helper. Stable by now: `File::try_lock`, `io::pipe`, `mem::DropGuard`, `cfg_select!`, `fmt::from_fn` (it builds a text with `write!` and `?`), `assert_matches!`, `get_disjoint_mut` of slices and `HashMap`, `extract_if` of `Vec` and maps, `str::floor_char_boundary`, `Path::with_added_extension`, async closures, `let` chains, `if let` guards, and `Allocator`.
- Before `unsafe`, look for a safe call in `std` or `rustix`. A `// SAFETY:` comment proves each precondition of the operation, not its purpose.
