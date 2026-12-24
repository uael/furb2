# furb-window: what widgets cannot reach

Load `rust` before you change a line here, and `rust-io` for `link.rs`, `program.rs`, `slot.rs`, `sent.rs` and `term.rs`. The head of each file says what it holds.

## Is it Rust at all?

A look, a word, a key, a color and an order are Python in `crates/furb-window/widgets/`, and need no build. Rust gets what a sandbox cannot do: cells and their width, the terminal, the clock, the disk, the session and programs beside the window. When a widget cannot say what it needs, give `draw.rs` one more option on a node that it has, never a shape with a name.

## The border to Python

Both sides of it change in one commit, since no type holds them together:

| From | To | Where it is read |
|---|---|---|
| a node such as `["t", {options}, pieces]`, made in `crates/furb-window/widgets/window.py` | cells | `Painter` in `draw.rs`. An option that it does not know does nothing and says nothing |
| what a widget asks, by `do(kind, ...)` | an act of the window | `Window::call`. An unknown kind shows as a line |
| what happened, by `Events::add` | the widgets | `receive` in `crates/furb-window/widgets/window.py`, then each `@on(kind)` |

## What must stay true

- **A step that holds a key or a press holds no line of the session.** Only such a step may speak for the person, and `sent.rs` judges it. A pointer that moves, a wheel, a focus and a key that goes up are no act: `Window::said` says which is which.
- **Nothing in the loop waits** but its one `poll`. What takes long runs as a program beside the window.
- **Hover and selection are drawn here with no step of the widgets**, by the names that the last frame gave to its cells. So they stay fast in any session, and a widget can only choose the colors `over` and `mark`.
- **What must outlive a window stands in its slot before it goes**, by `Stored` in `slot.rs` alone. It tells once why a disk refuses it and tries again. An error of the disk that leaves by `?` ends the window, with the draft that stood in its memory. A newer build takes the place of this process by `exec`, and a fault begins a new sandbox: both find the slot. `memory.rs` keeps the sandbox beside it, to begin fast and never as the truth: each way in must hold without it.
- One layout function alone hides rows, and it says how many.
- **An image goes only to a terminal whose name stands in `DRAWS`** of `term.rs` (85). Another one can answer `a=q` with OK and still show the signs that stand in the place of the image, so that answer decides nothing (60). There the name of the image stands, and a press opens it.
- A key costs the same in a session of ten messages and of ten thousand.
- No sign of control in a text reaches the terminal: `draw.rs` makes no cell of it, and `plain` in `window.rs` takes it out of a title, a copy and a status.
- A value of one step lives in the arena of that step. `KEY` in `counts.rs` bounds what a key takes from the allocator: `cargo xtask check counts` holds it, and `uv run xtask/check/counts.py key` names the lines that take most.
- `counts.rs` joins the files of `crates/furb-window/widgets/` by hand, and `texts` in `window.rs` reads the folder. When a file comes to `crates/furb-window/widgets/`, add it to `counts.rs`, else its cost is not measured.
