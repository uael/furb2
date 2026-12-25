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

- **`face.rs` is the only way between a window and what draws it**, since a native window stands on the same one. A byte of a terminal, its signals and its size stay in `term.rs`, and what draws, hides, scrolls or marks stays above the border.
- **A step that holds a key or a press holds no line of the session.** Only such a step may speak for the person, and `sent.rs` judges it. A pointer that moves, a wheel, a focus and a key that goes up are no act: `Window::said` says which is which.
- **Nothing in the loop waits** but its one `poll`. What takes long runs as a program beside the window.
- **Hover and selection are drawn here with no step of the widgets**, by the names that the last frame gave to its cells. So they stay fast in any session, and a widget can only choose the colors `over` and `mark`.
- **What must outlive a window stands in its slot before it goes**, by `Stored` in `slot.rs` alone. It tells once why a disk refuses it and tries again. An error of the disk that leaves by `?` ends the window, with the draft that stood in its memory. A newer build takes the place of this process by `exec`, and a fault begins a new sandbox: both find the slot. A snapshot of the widgets with the kits, one for all sessions, makes a start fast. It holds nothing of a session, and each way in must hold without it.
- A file that holds words of a person, such as the draft from his own editor, goes only once the next holder saved them: each step of an opening, such as a link of ssh or a terminal, can end the process, and what stood in memory alone is lost with it.
- Before you look in the code of now for why a window of a person computes or stands still, ask which build it runs: `lsof -p PID | grep -o 'builds/[0-9a-f]*'`. One that took a core for hours had stood six hours on an older build, and the windows of now took a twentieth of it.
- **What waits to go out stands twice on purpose**, in the state of the widgets and in the file of `sent.rs` (85). One outbox out of that file (45) saves some 10 lines. But a file that was torn then reads as one whose lines another window took over, so a word of a person is lost with no sign, and a message that waits loses its time: after a restart it stands beside its own row of the log.
- **A window that goes over leaves the terminal as it stands**, with its page, in the second screen and with no echo, so nothing blinks between two windows. Until the next one enters, no word would reach a person: `tell` in `crates/furb/src/talk.rs` gives the terminal back first, by `gives_back` of `term.rs`.
- One read of the terminal can hold a press, a drag and the way out, and `moved` runs once after all of them. So what must be told at an end hangs on what the widgets heard last, as `rests` of the pointer, and never on a timer that the next input replaces.
- One layout function alone hides rows, and it says how many.
- **An image goes only to a terminal whose name stands in `DRAWS`** of `term.rs` (85). Another one can answer `a=q` with OK and still show the signs that stand in the place of the image, so that answer decides nothing (60). There the name of the image stands, and a press opens it.
- A key costs the same in a session of ten messages and of ten thousand.
- After eight hours of use a window answers a key and the wheel as fast as a new one on that session, with at most 1.5 times its memory.
- What only some terminals can do, such as an image or a light under the pointer, turns on by their name, and elsewhere words and keys give the same.
- **What the session says goes to the widgets as it comes** (80). To gather it, for as long as the last step took, into one step (40) was built and measured with a fresh window on a session of 37 agents: the same time to the whole page and the same processor time, also for a window that got little of the processor, since the link brings many lines at once already.
- No sign of control in a text reaches the terminal: `draw.rs` makes no cell of it, and `plain` in `term.rs` takes it out of a title, a copy and a status.
- A value of one step lives in the arena of that step. `KEY` in `counts.rs` bounds what a key takes from the allocator: `cargo xtask check counts` holds it, and `uv run xtask/check/counts.py key` names the lines that take most.
