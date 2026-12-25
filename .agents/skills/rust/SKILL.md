---
name: rust
description: Use before you write, change or review any Rust of furb, also one function: state, types, errors, waits, files, processes, contracts, memory or unsafe.
---

# Rust in furb

A stranger reads the code once, finds nothing to take away, and can name the faults that it cannot have. `Cargo.toml` and `clippy.toml` hold what a machine can hold, each with its reason. When a lint is wrong in one place, put `#[expect(<lint>, reason = "<why it is safe here>")]` on the smallest item, and never pass it by another spelling. Nothing formats this code: two spaces, and a line that ends where a thought does, 140 signs at most.

## The order

1. Say in one sentence, with no word of code, what must hold: "a stop that was asked is never lost, also when the daemon dies". With no such sentence there is no test either.
2. Look for what stands: the contract of each crate that you touch (`crates/*/src/lib.rs`), then `std`, then the crates that are here.
3. Settle the state: which cases there can be, who owns each, what outlives a kill. This decides more than all code after it.
4. Write the contract and each signature, with the bodies as `todo!()`. Change that until nothing is left to take away: a value that is there twice, a field that only remembers where something stands, a branch that exists since a type permits too much.
5. Write the bodies. When one is not dull, go back to 3.
6. Plant the fault that step 1 forbids, and see it refused for that reason.

## Leave no place for a class of faults

Take the first that can hold it, and say which classes stay possible.

1. **No place:** one truth in place of two, one owner in place of a lock.
2. **A type:** an enum of the cases that can be, never flags and `Option`s that must agree. Parse once where it enters, into a type that needs no second look.
3. **Ownership:** a step takes its input by value, and gives what only it can make to the next one.
4. **One door**, which all must take.
5. **Many orders of events** on the pure part, with no process, disk or clock.
6. **A run of the real program**, killed at random moments.

## State

| What it is | Its home |
|---|---|
| It must outlive a kill | The log or a file, written before anything acts on it. A field in memory is a copy that a start makes again |
| It follows from something else | A function |
| It matters while one piece of work runs | A local of that `async fn` |
| One part changes it | A private field of that part, with one function for each change |

- What decides is a plain function: it takes the state, what happened and the time, and gives what to do. It awaits nothing and touches no disk, clock or process, so a test plays any order of events. What can fail comes first, then the commit, then the fields, then the effects.
- Walk each state against each event before the body: the same again, two at once, a stop, a failure, a late end, the owner goes, a kill before and after the commit, a thousand of them. A pair with no answer is a fault that somebody finds later.
- Never give a name twice. What comes late for a name that is gone finds nothing and is passed over.
- What only grows needs a bound, and somebody who takes out of it.
- The borrow checker refuses when two parts hold one value. Take fewer fields, end the borrow, `mem::take` the part, give the change back as a value, or store a key. A `RefCell`, a `Mutex` or a `clone()` that only makes it quiet moves the fault to run time.

## Errors

| Who reads it | Its type |
|---|---|
| A person, and the thing ends | `Fault`, a sentence: `fs::read(&path).map_err(Fault::at(&path))?` |
| The model that asked, and it goes on | words that say what to do instead: "it changed since you read it: read it again" |
| Code that reacts | an enum with one case for each reaction |

`unwrap_or_default()` on a read makes a disk that fails look like an empty file, and the next save makes that true. `NotFound` is mostly a case, and each other error goes up with its path. What input, a file or a peer can cause is an error. A broken rule of this code is an `assert!` before the wrong state is stored.

## Waits

- Decide in plain functions, wait in futures, and know at each `await` what a drop loses. What was done and nobody hears of now belongs in the log or in a piece of work of its own, never only in a future that another may drop.
- A piece of work owns what it needs and ends as a value that brings it back. An arm of a select awaits nothing itself: while it waits, no other piece goes on.
- `accept`, `read`, `write` and a limit are pinned outside of a select. A limit made in its arm begins again at each turn.
- What was read before a wait can be false after it, so look it up again by its key.
- What blocks or computes for longer than a frame goes to `spawn_blocking`, by value, and nobody can stop it there: what it writes must bear a cut.
- Each queue has a bound and somebody who meets it. Each wait on a process, a peer or the network has a limit, or a person sees it by its name and can stop it. Count tries within a span of time: where each new start succeeds before it meets the same fault, a success that sets the count to zero lets it start for ever.
- A timer stands still while the machine sleeps, so a wait for a stored moment reads the clock again.

## Files and processes

Ask of each effect: what stands after a kill at this line, who does the same at this moment, and how does the next process know that it happened?

- The intent is on the disk before the act, the end after it. "I do not know" is an answer, and a guess of 0 is none.
- A file appears whole: written beside, `sync_all`, `rename`, `sync_all` of the folder. What is mapped into memory is never written in place.
- To look first and then act is a race. Do the act that fails when another one was first: `try_lock`, `create_new`, `rename`.
- A lock is on the open file and not on its path, and each child that inherits it holds it too. Whoever waits for its end asks also whether its first holder lives, by number and birth. Two opens of one file are two holders, also in one process.
- A command leads a process group. Signal the group before you reap its leader, and take a number out of a file only with the birth that stands beside it. On macOS a process that forks at that moment escapes one signal, so signal again up to a bound: `EPERM` there means that only ended ones are left, `ESRCH` that none is.
- What a command writes goes to a file. A full pipe that nobody reads stops it.
- Several effects that must all happen are each tried, and the first fault is told at the end: a `?` in that loop leaves the rest undone.
- macOS gives a process that starts from the desktop 256 open files, and a shell many more. Its disk takes some 5 ms for a full sync, so no key waits for one.
- A peer is a stranger, also our own window of an older build. A line has a longest length, a refusal bears the key of what it refuses, and the same key again gives the same receipt with no second effect.

## Contracts

`lib.rs` holds every public item of its crate with its words, and calls private modules that do the work. No `pub use` from below. Take each promise to the first that can hold it: the signature, a name as `std` would give it, a `const` assertion, then a doc comment. That says what the item is for, and only what the caller cannot see: what must be true before, which failure he can act on, what a drop of a public `async fn` leaves, a cost that the name hides, `# Panics`, `# Safety`. It never says how it is done inside, how it was before, or the signature in words. A comment in a body gives the reason that the code cannot show.

## Memory

On what runs at each key, frame, event or row: do nothing when nothing changed, lend what stands somewhere (`Cow`, `&RawValue`, a closure that gets the text), fill the same buffer again, or put all that ends together into one arena. A `&str` in a struct for JSON refuses the first text with an escape, and a `Cow` without `#[serde(borrow)]`, or inside an `Option`, always copies: only a count of allocations shows it. Elsewhere write the clear form.

## Unsafe, and the border of the closed Python

Look first for a safe call in `std` or `rustix`. One operation stands in one block, all checks before it in safe code. Its `// SAFETY:` answers each condition of the function with a fact that a reader can check, and says who keeps it true. Between `fork` and `exec` make plain system calls alone: no memory, no lock, no `format!`.

Take each number from the guest as if an enemy wrote it: `usize::try_from`, a checked range, a bound before memory is taken. After a call into the guest its memory may have moved. A trap leaves it dead: go on from the saved memory. The host does work in an import that no fuel counts, so take fuel for it. Nothing that differs between two runs may enter: no clock, chance, address, environment or order of a hash.

## Read the diff as a stranger

Say in one sentence why each of these stands, or take it out: `bool` and `Option` in a signature, `_ =>`, `pub`, `clone()`, `Rc`, `dyn`, a text or a number that stands for a case, `.ok()`, `unwrap_or`, `as`, an index, a wait with no limit, two lines that must stand in this order, a new crate, and what the change left without a use.
