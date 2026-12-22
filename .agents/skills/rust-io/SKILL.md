---
name: rust-io
description: Use before you write or review Rust that awaits, starts a process, or writes a file, a lock or a socket.
---

# Rust at the edge

## One thread

One thread runs each task, under `#[tokio::main(flavor = "local")]`. So no future needs `Send`, no value needs `Arc` or a lock, and nothing changes a value between two awaits but the code that you read. Take the first form that fits.
1. **Futures in one function** borrow its state. A fixed number takes `join!` or `select!`, a changing number takes `FuturesUnordered` with a bound.
2. **A task** is what fails alone: a panic ends its task with each future in it. The owner spawns it with `JoinSet::spawn_local` and awaits it with `join_next_with_id`, which gives a panic as an error with the id of its task. A `JoinSet` that drops ends its tasks.
3. **A message** asks another task for what it owns: `tokio::sync::mpsc`, with the reply in an `unsync::oneshot`. A stream with one sender and no reply takes `unsync::spsc`. Never put a reply in it: when its receiver drops, the queue keeps the request and the asker waits for ever.
4. **Another thread** takes only what blocks or computes for long, by value, in `spawn_blocking`. No drop can stop it and the exit waits for it, so its work has a limit of its own.

```rust
pub async fn serve(from: &impl Source, mut asks: mpsc::Receiver<Ask>) -> Sizes {
  let mut sizes = Sizes::default();
  let mut work = FuturesUnordered::new();
  loop {
    tokio::select! {
      Some(ask) = asks.recv(), if work.len() < AT_ONCE => work.push(fetch(from, ask)),
      Some((ask, page)) = work.next() => sizes.took(ask, &page),
      else => return sizes,
    }
  }
}
```

`sizes` has one owner, each `fetch` borrows `from`, and the loop ends when the askers left and each fetch ended. `took` is a plain `fn`, so no `await` can split a change and no drop can leave half of one.

- The arms of such a loop await nothing. While an arm waits, no future of `work` goes on, and an arm that waits for one of them never ends.
- The append of a log and its sync stay on the one thread, so no `await` splits the check, the store and the change.
- A protocol with a peer is one `async fn`: its awaits are its steps, and their order is the protocol. What must survive is stored before the next step.
- Write `async fn`, in a trait too.
- A result that several await is an `unsync::OnceCell`. When the first caller fails or leaves, the next one runs the work again.

## Cancel and stop

- A future can end at each `await`: `select!`, a timeout, `try_join!` and a lost client drop it. Ask at each one what is lost. What must reach its end is a task whose owner outlives the asker.
- In a `select!` loop, `recv` and `accept` lose nothing when dropped. A `sleep` starts again at each turn: `sleep_until` a time that you keep. `send` loses its message: `reserve` first on `tokio`, and `try_send` on `unsync` gives it back, whether the channel is full or closed. `write_all` and `read_exact` lose their place: pin the future outside the loop and poll `&mut` it.
- `select!` takes a ready branch at random. Write `biased;` when one must win, such as the stop.
- A full channel has a chosen answer: wait, refuse or drop. Requests go one way between two owners and replies go by `oneshot`, which never waits: two owners that wait on the full inbox of each other never wake.
- Each wait on a process, a peer or the network has a limit, and its error names what it waited for.
- To stop: take no new work, tell the tasks, await them up to a limit, then abort.

## Processes

- A `Child` that drops runs on, and `kill_on_drop(true)` ends it without the processes that it started. So it leads a process group, and its owner is a type whose `Drop` signals the group with `rustix`. It takes the id from `Child::id`, which is gone once the leader is reaped, so the signal never meets a stranger. On macOS a process that forks at that moment escapes one signal: signal again until the system refuses, which there means that no live process is left, and give the loop a bound. A leader that ends by itself leaves its group alive.
- Read both pipes while you wait, since a full pipe stops the child. A grandchild can hold a pipe open after the child ends: bound that read.
- Work that must outlive this process takes a process group of its own, and under systemd a unit of its own, since the end of a unit ends all that it holds. Its end is a file, moved into place whole.

## Files

- Replace a file whole: write a new file in the same folder, `sync_all`, `rename` it over the old one, then `sync_all` the folder.
- A log only grows. Write a line with one `write_all`, and `sync_data` before anything acts on it. A new log needs a `sync_all` of its folder too.
- Cut a torn last line at the open and after a write that failed. Read the log as bytes: a torn line can end inside a character.
- A stored or sent shape only grows. A new field has a default, a reader passes over what it does not know, and no name changes its meaning. A test reads a file of each older shape.
- One writer holds `File::try_lock` as long as it writes, on a file that nobody replaces or deletes, since the lock is on the open file and not on its path. The system frees the lock of a dead process. A look at a pid file or a socket lets two processes that start at once both win.
- When an answer is lost, the effect can stand. Store the intent first, under a key that the next process computes again, and look for the effect before you repeat it.
- A stored time comes from the system clock. A timer stands still while the machine sleeps, so a wait for a stored time reads that clock again at least each minute.
