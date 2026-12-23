---
name: measure
description: Use before you measure, compare or speed up code, or claim that it is fast, small or unused.
---

# Measure

- Before you build, multiply: how many times, how many bytes, on disk, network, memory and CPU. The large gains are in the design.
- Choose the one number that a person feels, such as the time from a key to the answer. Measure it on real input at its real size, and at ten times that size.
- Use the release build. Run the two versions in turn, and give the median, the spread and the count. A difference inside the spread is none.
- Show that the measure can fail: a version known to be slower must read slower.
- Profile, change one cause, measure again. Take the change out when the number stays.
- For memory, take the peak of the process and its growth over many repeats.
- Guard a number with a count in a test, such as allocations, bytes or queries. Seconds change with the load of the machine.
- To take allocations away, run `uv run check/counts.py <path>`: it names each line that takes one. Look first for the borrow that makes the copy needless, then for a list that keeps its room. When a merge raises a count, find its new line before you move the bound.
- An empty search does not prove that code is unused. Start from each entry point and from records of real use, and say what neither covers.
## The bench against other harnesses

`bench/bench.py` plays the same real tasks in furb, Claude Code, Pi, fx, opencode and goose, and `bench/runs.jsonl` holds each run. Its first lines say each command.

- `play` with `--furb`, `--root` and `--label` for the program that you judge, then `table` and `verdict` with that label. `why`, `parts` and `turns` say where the tokens of one run went.
- Compare harnesses only on the same tasks, several runs of each: one task alone moved by three times between two runs.
- A judge counts only when `prepare` says that it holds: the known solution passes, and no change fails.
- The token of a subscription goes only through the program of Claude, so opencode, goose and fx are compared on the cheap model alone.
- The count that furb shows leaves out what a stopped reply wrote. The bench estimates it.
- Start a long round as a process of its own: a round that ran inside a session was lost with that session. `finish` judges a run that was cut.
