---
name: rust
description: Use before you write, change or review any Rust here, also one function. It teaches the order of the work, the shape of a function, types, errors, contracts and their docs, and names the skill to load beside it for state, futures, files, memory or unsafe.
---

# Rust

The bar: a stranger reads the code once, finds nothing to take away, and can name the faults that it cannot have.

| When you touch | Load also |
|---|---|
| A field, flag, enum, map, id, or a refusal of the borrow checker | `rust-state` |
| `async`, a wait, a select, a limit, something that can be stopped | `rust-futures` |
| A process, file, folder, lock or socket | `rust-io` |
| A copy, a buffer, a large value, a hot loop | `rust-memory` |
| `unsafe`, a pointer, bytes as a type, the border to wasm | `rust-unsafe` |
| A test of any of it | `testing` |

`Cargo.toml`, `clippy.toml` and `.cargo/config.toml` hold each rule that a machine can hold, each with its reason: a warning fails `cargo clippy --workspace --all-targets`.
When a lint is wrong in one place, put `#[expect(<lint>, reason = "<why it is safe here>")]` on the smallest item. Never pass it by another spelling: `drop(result)`, `_ = result` and `let _kept = result` hide an error as `let _ = result` does.
Nothing formats this code. Write as its neighbors do: two spaces, and a line that ends where a thought does, at most 140 signs long, since `check/size.py` counts a longer one as two.

## The order of the work

1. **Say what must hold**, in one sentence with no word of code: "a stop that was asked is never lost, also when the daemon dies". A change with no such sentence has no test either.
2. **Look for what stands.** Read the contract of each crate that you touch, `crates/*/src/lib.rs`, then `std`, then the crates that are here already. Half of what one wants to write exists.
3. **Settle the state**: which cases can be, who owns them, what must outlive a kill. This decides more than all code after it.
4. **Write the contract**: the signature and its doc comment, as the caller wants to read them. When the comment needs an "and", or a "must not", cut again.
5. **Write the body.** It should be dull by now. When it is not, go back to 3.
6. **Plant the fault** that step 1 forbids and see the test, the lint or the compiler refuse it for that reason.
7. **Read the diff as a stranger**, by the list at the end.

To judge a claim about the language, a crate or a lint, compile it. A case answers in seconds and waits for no lock of cargo:
```sh
uv run .agents/skills/rust/case.py run /tmp/case.rs compio futures-util   # compiles it and runs its `main` or its tests
uv run .agents/skills/rust/case.py lints /tmp/case.rs                     # what clippy says by the rules of this workspace
uv run .agents/skills/rust/api.py compio-io 'fn (read|write)'             # what a crate offers, in the version of Cargo.lock
```

## Leave no place for a class of faults

Think in classes, not in single faults. For each class that the code can have, take the first step that can hold it.
1. **No place.** The code where it could stand does not exist: one truth in place of two, one thread in place of locks, a crate feature left off. The interpreter reaches no clock, chance or file of the machine: its linker gives it the time of the event, numbers drawn from its row, and the texts of the library.
2. **A type.** The wrong state has no value: an enum of the cases, never flags and `Option`s that must agree. A private field and one constructor guard the rest, in a module of their own, since all code of a module reaches its private fields.
3. **Ownership.** The wrong order or author does not compile: a step returns a token that only it can make, and the next step consumes it. `rust-state` shows how to seal one.
4. **One door.** One function parses what enters, from a file, a peer or a person, into a type that needs no second check.
5. **A proof with no process, disk or clock**: many orders of events, as `check/orders.py` plays them on the text that an agent runs.
6. **A run of the real program** with real kills: `check/kills.py` at random moments, `check/breaks.py` for each order that once broke it.

Say which classes stay possible. When two designs come close, take the one that leaves fewer.
Go one step down when the type costs its readers more than the fault: no brand by lifetime, no type parameter for a state that is stored or chosen at run time, no newtype for a value with no rule.

## One function, twice

Both ask a job to stop. The first compiles, passes a test of the good case, and can kill the daemon.

```rust
// Bad
pub fn stop_job(folder: &PathBuf, wait: bool, force: bool) -> Result<bool, Box<dyn Error>> {
  let pid: i32 = fs::read_to_string(folder.join("claim")).unwrap_or_default().trim().parse().unwrap_or(0);
  if force || pid > 1 {
    unsafe { libc::kill(pid, if force { 9 } else { 15 }) };
    fs::write(folder.join("stop"), "")?;
  }
  if wait { while !folder.join("end").exists() { thread::sleep(Duration::from_millis(50)) } }
  Ok(true)
}

// Good
/// Asks the job in `folder` to stop. It stays open until [`run`] gives its end.
pub fn stop(folder: &Path) -> io::Result<()> {
  if !folder.exists() || folder.join("end").exists() {
    return Ok(());
  }
  // The mark stands before the signal, so a supervisor that has not begun yet reads it.
  replace(&folder.join("stop"), b"")?;
  let Ok(claim) = File::open(folder.join("claim")) else { return Ok(()) };
  if held(&folder.join("lock"))?.is_none() && let Some(supervisor) = pid(&claim, SUPERVISOR) {
    match kill_process(supervisor, Signal::TERM) {
      Ok(()) | Err(Errno::SRCH) => {}
      Err(why) => return Err(why.into()),
    }
  }
  Ok(())
}
```

| In the bad one | What it does | In the good one |
|---|---|---|
| `unwrap_or(0)` | A claim that is missing or torn becomes 0, and a signal to 0 goes to the own process group: the daemon and all beside it | `pid` gives `Option<Pid>`, so "none" cannot be sent a signal |
| Signal, then mark | A supervisor that starts between the two sees no stop and runs on for ever | The mark first. The comment tells why, since the order looks free |
| The number out of a file | Its process may be gone, and a stranger has the number | Only while the lock says that this supervisor lives |
| `wait`, `force` | Four functions in one, and `stop_job(&f, true, false)` says nothing at its call | One job. Who waits calls `run`, and that one does the forcing, by its limit |
| `Ok(true)` | Always true, so each caller checks what tells nothing | `()`, since asking is all that it does |
| `Box<dyn Error>`, the ignored result of `kill` | Nobody can react, and one failure is silent | The one failure that is fine stands there by its name. The rest goes up |

## Types

- `match` names each case, so a new case fails to compile where nobody handles it. An enum that another crate can grow, as `io::ErrorKind`, takes `if` or `matches!`. Destructure a struct whole where each field counts, as in an encoder or `PartialEq`.
- Two arguments of one type that can be swapped take types of their own, or one struct with named fields.
- An enum holds a closed set. A trait is for cases that others add. `dyn` is only for a value whose type has no name, or where a crate asks for it.
- Take `&str`, `&Path` and `&[T]` for what you read, and the value for what you keep. A generic needs two types that call it.
- `From` never fails and never guesses: a conversion with a fallback is `TryFrom`.
- A number from outside takes `checked_` or `saturating_` operations: an overflow panics in release too.
- Compare a length that an interpreter or a peer gives with a bound before you take memory for it. Fuel does not count the work of a host function, so bound that work too.

## Errors

Ask who reads the error and what he does then. That gives its type.

| Who reads it | Type | Example |
|---|---|---|
| A person, and the thing ends or cannot begin | `Fault`, a sentence. `?` takes any error into it | `fs::read(&path).map_err(Fault::at(&path))?` |
| The model that asked, and it goes on | `Outcome<T>`, words that say what to do instead | "it changed since you read it: read it again" |
| Code that reacts | An enum with one case for each reaction, holding what the reaction needs | `Stopped::Cut { program, why }` against `Stopped::Raised(why)` |
| Code that reacts to one kind | The error of the crate, asked for that kind | `Err(why) if why.kind() == ErrorKind::NotFound => Ok(None)` |

```rust
let text = fs::read_to_string(path)?;                             // Bad: "No such file or directory (os error 2)". Which one?
let text = fs::read_to_string(path).unwrap_or_default();          // Worse: a disk that fails looks like an empty file, and the next save makes it true
let text = fs::read_to_string(path).map_err(Fault::at(path))?;    // Good
```

- What input, a file, a process or a peer can cause is an error value. A broken rule of this code is a bug: `assert!` it before the wrong state is stored or sent, and never put a default in its place.
- A panic in `spawn_blocking` comes back as an error, and other work goes on. A panic on the loop ends the daemon, and the next one goes on from the log. A `Drop` never panics, since a second panic ends the whole process.
- When the code goes on after an error, it tells the error and what happens instead.
- The words name the thing, what happened to it, and what helps, with no word of the inside: not "invalid state 3".

## Crates and their contracts

A person reads this code, not only an agent. He opens a crate at its `lib.rs`, and knows from there what it does and how to use it.
- A crate has one job, which its name says. Cut where a reader would need two subjects at once, never by size alone.
- The crates depend on each other in one direction, so there is an order in which to read them. When two need each other, the type that they share belongs to the lower one.
- `lib.rs` is the contract. Each public type, function and trait stands there itself, in reading order, as in a C header. No `pub use` brings one from another module of the crate, since the reader would have to follow it. A type of a lower crate that stands in its signatures, as `Fault`, it passes on. A public module is a contract too, in its own file.
- A public function only calls the function of a private module that does the work. A body that reads one field or builds one value stays: it already reads as a header.
- The private module is a child of the contract, so it reaches the private fields of a contract type. Never widen a field for it.
- What only its maker must know stands in the private module. What no other crate uses is not public.
- A module becomes a crate with its file as it stands, so that git follows it and an open branch still merges: the contract holds the type as `pub struct Config(config::Config)`, and each of its methods calls the one of the same name in there. A type with public fields cannot be wrapped so: give its private methods names of their own, and never turn them into free functions, which moves each line and loses the file for git. `check/contracts.py --uses <file>` tells what a module must offer.
- `check/contracts.py` holds the rules on `pub`, on `pub use`, on bodies and on unused items, and `cargo xtask check docs` each link and example.

### The words of a contract

They answer what a caller asks, in his order: what is it for, what does it give, what must come first, what does a failure mean, what does it leave to me.

```rust
/// Takes a path and tries to lock the file. Returns Ok(Some(file)) if successful, None otherwise.   // Bad: the signature again
pub fn held(path: &Path) -> io::Result<Option<File>>

/// Takes the lock of the file at `path`, which is made when it is missing. It gives nothing while another process holds it.
///
/// The lock ends with the last copy of the file that this gives, so also with each process that got one.   // Good: the fact that bites
pub fn held(path: &Path) -> io::Result<Option<File>>
```

- One word for one thing, in all crates. Search the contracts for the word that stands already.
- A link to each item that it names, and a real example only where the signature leaves a doubt.
- No history, no plan, no word on how it is done, and nothing that the next commit makes false.
- Whether a person understands it, only a fresh reader shows: give one the `lib.rs` alone, and ask what a user would ask.

## Shape

- The function that decides holds the branches. Its helpers compute and do not ask which mode the caller is in.
- Leave early what is not the subject: `let Some(one) = ... else { return ... };`, so the subject stands at the left.
- Inline a function with one caller, unless its name spares the reader its body or a contract calls it. No trait with one type, no builder for three fields, no parameter that each caller gives alike.
- A module reads from the top: public types, public functions, then each helper below its first caller. Each item is as private as it can be and has one path.
- A comment in a body says why, where the code looks free to be otherwise. It restates no code.
- When the code makes your change awkward, first change its shape in a commit that alters no behavior, then make the change.
- Before you add a crate read its code, and look at what it brings: `cargo tree -e normal -i <crate>`, the seconds of a clean build and its size in the program.
- Look in `std` before you add a crate or a helper. Stable by now: `File::try_lock`, `io::pipe`, `mem::DropGuard`, `cfg_select!`, `fmt::from_fn` (it builds a text with `write!` and `?`), `assert_matches!`, `get_disjoint_mut` of slices and `HashMap`, `extract_if` of `Vec` and maps, `str::floor_char_boundary`, `Path::with_added_extension`, async closures, `let` chains, `if let` guards, and `Allocator`.

## Read the diff as a stranger

Stop at each of these, and say in one sentence why it stands, or take it out:
- `bool` and `Option` in a struct or a signature, `_ =>`, `pub`, `clone()`, `Rc`, `'static`, a type parameter, a new crate;
- `unwrap_or`, `unwrap_or_default`, `.ok()`, `let Ok(..) = .. else { return Ok(()) }`: which failure does it hide, and who hears of it?
- `as`, an index, a length from outside, a loop or a wait with no bound;
- two lines that must stand in this order: does the type or a comment say so?
- what the change made useless and did not take away: a function, a field, a word in a contract, a test.
