---
name: measure
description: Use before you measure, compare or speed up anything, before you build what must hold at a large size, and before you say that something is fast, small, cheap or unused.
---
# Measure
A number counts when it could have come out otherwise, when a person feels it, and when it leads to a decision. Take the steps in this order: most stop at the first two.

## 1. Multiply before you build
How many times, times how much: of the disk, the network, the memory, the processor and the tokens. The large gains are in the design, and no profile finds them later.
Take the largest real case and ten times that, not the case on your desk. A session here has had hundreds of agents, ten thousand commands and a gigabyte of results.

> Each agent reads a text of 1,000 tokens at its start. It stands in the cache for each later reply, at about a tenth of the price. An agent with 100 replies pays 11,000 tokens for it. If it saves one wrong reply of 20,000, it stays.

- **A frame has 16 ms**, from a key to what it shows. One synced write took 24 ms on a busy machine. So nothing that syncs stands between a key and its frame, however fast it is on yours.
- **What each act costs, times the acts.** 1 ms for each entry is nothing at 100, and at 50,000 entries it is the start that a person waits for.

## 2. Choose the number that a person feels
| He feels | Command |
| --- | --- |
| The start, a key, the memory and the disk while furb rests | `python3 check/better.py --feel`, and `--feel PROGRAM READY` for another program in the same terminal |
| How long the largest session takes to open | `python3 check/open.py` |
| How long a change takes from its last word into main | `cargo xtask bench` |
| What a real task costs and how long it takes, against other harnesses | `bench/bench.py`, below |

| What guards it, since a count does not change with the load | Command |
| --- | --- |
| Calls of the allocator for a key, a call, a message, with the line that takes each | `uv run check/counts.py key call` |
| Tokens before the first turn, and lines of Rust | `check/size.py`, with `--since <revision>` for what grew |
| Whether each aspect is better than what furb replaces | `python3 check/better.py` |
| Whether the checks are fast and say the same each time, at rest and under load | `python3 check/steady.py` |

Then say before you measure what you will do with each result. When both lead to the same act, do not measure.

> Bad: "This kit makes each step 40 % slower", so it is written again.
> Good: it adds 40 µs to a step, and a step comes with a reply of seconds. A thousand of them are 40 ms. Change nothing.

A share alone says nothing. Give the seconds, and how often they come.

## 3. Compare two builds on a busy machine
The machine is never yours alone. At a load of 86 the same work took nine times as long by the clock.

`python3 .agents/skills/measure/pair.py '<command>' '<other>' '<slower>'` does what follows for two commands.
- **In turn, in pairs.** First the one, then the other, then the other way round. Ten of the one and then ten of the other measure who else worked.
- **On the same input.** For a change of a kit, the same events with it and without it.
- **Give the median, the spread, the count and the load.** A difference inside the spread is none.
- **Have a control.** A version known to be slower must read slower. When it does not, throw the numbers away, as one try here did for its largest size and kept the rest.
- **Processor time for the work, the clock for the wait.** Processor time grew: it computes more. Only the clock grew: it waits, for the disk, a lock, a process or the machine. A person feels the clock, and you compare builds by the processor.
- **A count before seconds**, whenever one exists: allocations, bytes, rows read, processes begun, requests. It says the same on each machine, and it can stand in a test.
- **A count that changes from run to run has no fixed end.** A round that waited for "any entry" gave 21 or 24 allocations. Wait for the one entry that ends the act.
- **The build that ships.** A debug build of Rust tells nothing. `check/orders.py` runs the engine in the Python of your machine and not in the sandbox: the same loop took 36 ms there and 82 ms in it. So it tells which of two texts is slower, and never how long a person waits.

## 4. Find where the time went
Do not read code for it. Cut the time at borders that something already wrote down, and look where it is.
1. **The log.** `python3 check/log.py <folder of the session>` gives each row the seconds since the row before.
2. **The files of a job.** Each command has a folder `jobs/<name>`, and its files are born one after the other: `job.json` when the daemon asked for it, `supervisor`, `claim` and `alive` while its keeper starts, `end` when it is over. Their births tell whether the wait was before the command, in it, or after it:

   ```sh
   stat -f '%FB %N' <jobs>/<name>/* | sort      # macOS
   stat -c '%.W %n' <jobs>/<name>/* | sort      # Linux
   ```
3. **The threads.** On macOS `sample <pid> 2` says where each one stands. Take it several times while it is slow: what stands there each time is the cause, and what stands there once is chance.
4. **The parts add up to the whole.** When they do not, the part that you did not measure is the one that you look for.

Then change one cause, and measure again as before. Take the change out when the number stays: it is code with no reason.
For memory, take the peak of the process and its growth over many repeats. For allocations, the skill `rust-memory` says how to take one away. When a merge raises a count, find its new line before you move the bound.

## 5. Tokens and the cache are a cost
- What a reply costs: what is new, what is written into the cache, what comes out, and a tenth or so of what comes from the cache. Give the four apart. The sum of all hides which one moved.
- The cache holds what stands before the first byte that changed. A time, a count or an order that changes near the front makes all behind it new, at each reply.
- Fewer tokens in one reply is no gain when it takes one reply more. Count to the end of the task.
- A text that is shorter and teaches less costs a wrong turn. Take away what changes no decision, and keep each fact that does.

### The bench against other harnesses
`bench/bench.py` plays the same real tasks in furb and in other harnesses, and `bench/runs.jsonl` holds each run. Its first lines say each command.
- `play` with `--furb`, `--root` and `--label` for the program that you judge, then `table` and `verdict` with that label. `why`, `parts` and `turns` say where the tokens of one run went.
- Compare only on the same tasks, with several runs of each. One task alone moved by three times between two runs.
- A judge counts only when `prepare` says that it holds: the known solution passes, and no change fails.
- The token of a subscription goes only through the program of Claude, so opencode, goose and fx are compared on the cheap model alone.
- The count that furb shows leaves out what a stopped reply wrote. The bench estimates it.
- Start a long round as a process of its own: one that ran inside a session was lost with that session. `finish` judges a run that was cut.

## 6. Keep it
Guard the number with a count in a test, bounded from both sides, as `held` in `crates/count.rs`: under a loose bound the next needless copy passes.

```rust
assert!(calls <= bound, "a {name} takes {calls} calls of the global allocator, and {bound} at most");
assert!(calls + LOOSE >= bound, "its bound of {bound} is loose: set it to {}", calls + 1);
```

Bad: `assert!(took < Duration::from_millis(5))`. It fails when somebody builds beside it, and then someone writes 50.
What no count can hold gets a case that makes the slowness itself, as `slow` in `check/breaks.py` does with a pipe in the place of a file.

## One measure, from the question to the change
**The question.** Some commands of a session began seconds after they were asked for. Why?
**The first answer was wrong.** The daemon saves the memory of an agent now and then. The search for the pages that changed had been measured, 8 ms, so "a save is cheap" stood in the design, and everybody looked for the time elsewhere: the start of a process, the shell, the load.
**What was wrong in it.** 8 ms was one part of the act. Nobody had measured the write behind it, and nobody had said so.
**Where the time was.** The births of the files of the slow jobs lay before the start of their keeper, so the daemon had not asked yet. Seven samples of it while it was slow: in five of them its one thread stood in that write. It wrote 6 to 9 MB, and on a busy disk that took up to 4.4 s. In that time it heard nobody.
**The multiplication that nobody had done.** 8 MB at each save, on a disk that others fill, on the thread that serves each agent.
**The change.** Not a faster write but another place for it: a thread of its own writes over a clone of the file and renames it. The daemon goes on.
**What holds it.** Not a time. `slow` puts a pipe that nobody reads in the place of the file, and a command must end while the save waits.

What to take from it: measure the whole act from outside first and then its parts, say which part you did not measure, and look at a slow thing while it is slow.

## Is it unused?
An empty search does not prove it. Start from each entry point and from records of real use, and say what neither covers. A kit reaches a name of the engine by its text, and a person types a command that no code calls.
