# furb-window: what a widget cannot reach

What a person sees is Python in `window/`, and its rules stand in `window/AGENTS.md` and the skills `window` and `design-window`. Here stand the terminal, the link to the session, the clock and the disk. Before you add a look here, look for the way that needs no Rust.

- One layout function alone hides rows, and it says how many.
- Only a step that a key or a press began speaks for the person. `src/window/sent.rs` lets a line out, so nothing sends beside it.
- A key costs the same in a session of ten messages and of ten thousand. `cargo xtask check counts:key` tells which lines take the most.
- `check/window.py <scenario>` plays the real program, and `check/motion.py` what moves between two images. A rule of a pure part, as in `sent.rs`, has its test in the crate.
