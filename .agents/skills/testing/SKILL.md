---
name: testing
description: Use before you write, change or delete a test, or choose what proves a change.
---

# Tests

A test protects a rule that a caller can see, through the public API. It stands when all the code behind it is written again.
Before you add one, name the rule, the fault that breaks it, and why no type, lint or other test holds it.
A type that refuses the wrong use needs no test. When its refusal must stay, write it as a `compile_fail` doc test beside a twin that compiles and differs in that one place, since stable Rust does not check the code of the error. `cargo test --doc` runs it, and nextest does not.
A test of a race asserts that the race came, as "a stop stood in the log and no mark in the folder at the kill", and fails with "this proves nothing" when it did not.
`python3 check/breaks.py --broke <revision> <case>` plays a case on an older build, and fails when the case holds there.
See it fail for that fault before you trust it: `CARGO_BUILD_WARNINGS=warn` lets a fault that also warns reach the test. A test of a fix fails on the code before the fix.

## The pure core: try them all

- Enumerate in place of examples: each order of calls up to a bound, with the store failing at each place, then a new process on what the store holds.
- Compare the new process with the live one, and state the rule: at most once, nothing told is lost, the same state after a replay.
- Choose the largest bound that runs in under a second.

## The rest

- An expected value is one literal from the rule, never computed as the code computes it. Compare whole values with `assert_eq!`.
- Time is a value or the paused clock: `#[tokio::test(flavor = "local", start_paused = true)]`, with the feature `test-util` of `tokio` in the dev-dependencies. The paused clock jumps over a wait while a real process runs, so a test of a process takes the real clock. A test awaits the event, never a sleep.
- Fake only what is outside, such as a model, the network or a disk that fails, with the order and the errors of the real one.
- Each test owns its folder and ends its processes.
- One test program for each crate, `tests/suite/main.rs`, with `#![cfg(test)]` at its top so that its helpers can `unwrap` too. Each file directly in `tests/` links a program of its own.
- A few runs start the real program and kill it at random moments, also between two builds. They print their seed, and run in the background after the landing.
- A test that fails sometimes is a defect. Look for the race in the product first.
- Delete a test that breaks when behavior stays, or that proves a rule again. Name what still holds the rule.
