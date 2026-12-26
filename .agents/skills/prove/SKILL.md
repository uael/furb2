---
name: prove
description: Use before you write, change or delete a test, a story or a planted fault, before you repair a fault, when a check is red or fails only sometimes, and before you say that something holds, is fast or is unused.
---

# Prove it

`check/stories.toml` says what a person does and what he then sees. A story is green once its play ran on the real program. No word of an agent makes one green.

## Where a rule is proved

Take the first row that can see its fault, and add nothing where a row above or a type sees it already.

| Way | It sees | It never sees |
|---|---|---|
| A type, with a `compile_fail` twin beside one that compiles | a use that is wrong each time | a value |
| A story in the window, with a scripted model | what a person sees and presses, over the whole path | why it is so |
| Random orders of events on the engine | what an agent reads, asks and waits for | a real shell, a real model, the window |
| A test in a crate | a pure rule on thousands of orders, or a failure at each place | processes, the disk, Python |
| One long life of one agent, with kills | what only grows: memory, log, start, the longest wait | a loss of power |

A test that breaks when the code is written again and the behavior stays is no good test. Neither is one in which a sleep or the speed of the machine decides. Its first line says what was wrong for whom, so that the next one can throw all the rest away.

## A fault, in order

1. **See it again** by the smallest thing that shows each property that was told. Until then you do not know the cause, and rule nothing out. What stands still before a person stays as it is until you read its log, its state and its processes.
2. **Go back to the first wrong decision.** Ask at each step "was all still right here?". A line, a person, "a race" and "the load" are no causes: ask what let that line be written.
3. **Take its place away**: no code where it could stand, a type, one door. A second repair for one idea means that the idea is wrong.
4. **See the case fail** by the law that you mean, and not by a crash. Then repair, see it hold, and plant the fault once more.
5. **Look for its brothers** by the cause, and not by the words of the case.
6. Take out what the repair made useless, and commit with `fix: `.

*One example.* After `forget()` an agent ran its last program a second time. Its past was right, and what the next reply was asked with was the old one: a count of the turns that the model has stood beside the turns, and was true until something changed them. The cause is one truth in two places. The repair keeps no count and compares both lists, so nothing can be old.

## A check that can be trusted

- The good case comes first, and what is judged is there first: "nothing wrong is on the screen" also holds on an empty one.
- Its planted fault breaks the rule by one word, and the named law sees it.
- It waits for the event itself, such as a row of the log or a word on the screen, and for each event that says failure too. The bound of a wait is one that a busy machine never meets.
- It says how many cases it ran, and fails at none.
- It has a folder, a home and a port of its own, and ends its processes and theirs.
- To prove a race, let a copy delay only the step that you suspect. Runs that hold prove nothing for a fault that was seen once.
- A stand-in is copied from the real thing, never from what the code under test looks for.

When it is red, first see whether the commit before yours is red too. One that fails sometimes is a defect of the product until you showed that it is one of the test. Before you change what it expects, name the rule that says that the new behavior is right.

## Measure

- Say the question and the number that would change your decision, before you run anything.
- Put a case whose answer you know through the same code first. When what you count is a part, name what the number leaves out before you say it.
- Compare two builds in turn, on one machine and in the same minutes, on the real size: a log of weeks, and not a new one. Give the median and the worst. While others fill the machine the clock says little: divide the time of the processor, `ps -o time= -p PID` before and after, by 200 steps.
- Before you call something unused, find a known use by the same search, and look where people used it for years.
- Look at the profile before you make something faster, and take away work before you speed it up.
