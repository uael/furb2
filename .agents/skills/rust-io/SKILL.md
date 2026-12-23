---
name: rust-io
description: Use before you write or review Rust that awaits, starts a process, or writes a file, a lock or a socket.
---

# Rust at the edge

## One thread

One thread owns a session: `session::live` is the future of one `Runtime::block_on`, which asks neither `Send` nor `'static`. So a future borrows, its state needs no `Arc` and no mutex, and nothing changes a value between two awaits but the code of that thread. Only what the interpreter holds and calls is `Send`, as the `Arc` of its library, since wasmtime asks for it. Take the first form that fits.
1. **Futures in one function** borrow its state. A fixed number takes `join!` or `select_biased!`, a changing number takes `FuturesUnordered`.
2. **A `Task` of the loop** owns what it needs and ends as a `Done`. `Session::took` is the one place that hears it, changes the state and gives the tasks that follow. So no channel stands between two parts.
3. **Another thread** takes only what blocks or computes for long, by value, in `spawn_blocking`, as `apart` does. Its closure and its value are `Send` and `'static`.

```rust
async fn serve(from: &impl Source, asks: Vec<Ask>, most: Duration) -> Sizes {
  let mut sizes = Sizes::default();
  let mut work: FuturesUnordered<_> = asks.into_iter().map(|ask| fetch(from, ask)).collect();
  let mut late = pin!(sleep(most).fuse());
  loop {
    select_biased! {
      () = late => return sizes,
      done = work.next() => match done {
        Some((ask, page)) => sizes.took(ask, &page),
        None => return sizes,
      },
    }
  }
}
```

`sizes` has one owner, each `fetch` borrows `from`, and the loop ends when each fetch ended or the time is over. `took` is a plain `fn`, so no `await` can split a change and no drop can leave half of one.

- The arms of such a loop await nothing. While an arm waits, no future of `work` goes on, and an arm that waits for one of them never ends.
- The check, the commit and the change of the state stand between two awaits, so the log is written on the thread of the loop.
- A future of `FuturesUnordered` that panics ends the whole loop. A panic in `spawn_blocking` comes back as `JoinError::Panicked`.
- `compio::runtime::spawn` takes only a `'static` future, and a dropped `JoinHandle` cancels it. Nothing here needs it.
- The pool has 256 threads. Each job that the daemon awaits holds one, and so does each `Child::wait`. With all of them busy, the next `spawn_blocking` stops the loop itself until one is free.
- A read or a write takes its buffer by value and gives it back in a `BufResult`. `&UnixStream` reads and writes, so one future can read a stream while another writes it.

## Cancel and stop

- A future can end at each `await`: `select_biased!`, `timeout` and `try_join!` drop it. Ask at each one what is lost. What must reach its end is a `Task`, since the loop drops one only when it ends itself.
- Drop no `accept`, `read` or `write` that has begun: the driver does it as soon as the socket is ready, so a connection or bytes go with the future. `write_all` also loses its place. Push it to the loop, or pin it outside and poll `&mut` it.
- `spawn_blocking` that is dropped before its first poll never runs. One that has begun runs on, and nobody hears its end. The end of the process waits for no thread of the pool and cuts what runs there.
- `sleep` counts from its first poll. An arm that makes one starts again at each turn, which is right only when the time is computed anew, as `rest` does. Else pin it outside the loop.
- `timeout` drops the future that it takes. Give it `wait.as_mut()` when that one must go on.
- `select_biased!` takes the first ready arm, so put first what must win, such as the stop. `select!` takes one at random.
- `unix::signal` hears from its first poll until it ends or drops. Before and after that, the signal does what it does by default, and TERM ends the process. So poll it once before anything else, as `job::keep` does.
- The log is the queue of each client, and `sends` reads on from the last row that this client got. So a slow client holds up nobody.
- A wait on a process, a peer or the network has a limit, or it is an open call that a person sees by its name and can stop. Its error names what it waited for.
- The daemon needs no orderly end: a kill at any moment is one. Only `furb run` ends its jobs, with `job::quit`.

## Processes

- What must outlive the daemon is a job: a folder made whole, and a supervisor, `furb keep <folder>`, in a session of its own. It gets the lock of the folder as its stdin and puts `end` into its place whole. It writes its own id into `claim`, and the command adds its own between its fork and its exec, so no command runs that the claim does not name. The daemon waits for the lock and reads that file, so a new daemon hears the end as well.
- Where a future waits for a child, use `compio::process::Command`. `wait` takes the `Child` by value, so take its `id` first. A `Child` that drops runs on, and one that nobody waits for stays as a zombie. A `wait` that has begun still reaps its child after it was dropped.
- `Child::kill` ends the leader alone. So a command leads a process group, and `rustix` signals the group. A leader that ends by itself leaves the rest of its group alive.
- The number of a group is its own while one of its processes lives or its leader is not reaped. After that it can go to a stranger.
- On macOS a process that forks at that moment can escape one signal: signal again, up to a bound, until the system refuses. A group where only ended processes are left answers `EPERM` there, and one that is gone answers `ESRCH`.
- What a command writes goes to a file. A full pipe that nobody reads stops the child, one that a grandchild holds stays open after the child, and none outlives the daemon.

## Files

- Replace a file whole with `files::replace`: a new file in the same folder, `sync_all`, `rename` over the old one, then `sync_all` of the folder.
- The log is SQLite in WAL mode with a full sync. What belongs together stands in one transaction, and nothing acts on an entry before its commit.
- Read as bytes a file that still grows: its last character can be torn, as `job::more` allows for.
- A stored or sent shape only grows. A new field has a default, a reader passes over what it does not know, and no name changes its meaning. A test reads a file of each older shape.
- One writer holds `File::try_lock` as long as it writes, on a file that nobody replaces or deletes, since the lock is on the open file and not on its path. A child that inherits the file holds the lock too, and the system frees it once each holder is gone. A look at a pid file or a socket lets two processes that start at once both win.
- When an answer is lost, the effect can stand. Store the intent first, under a key that the next process computes again, and look for the effect before you repeat it.
- A stored time comes from the system clock. A timer stands still while the machine sleeps, so a wait for a stored time reads that clock again at least each minute.
