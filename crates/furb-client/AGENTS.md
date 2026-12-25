# furb-client: what widgets cannot reach

Load `rust` before you change a line here, and `rust-io` for `link.rs`, `program.rs`, `slot.rs` and `sent.rs`. The head of each file says what it holds.

## Is it Rust at all?

A look, a word, a key, a color and an order are Python in `crates/furb-client/widgets/`, and need no build. Rust gets what a sandbox cannot do: cells and their width, the terminal, the clock, the disk, the session and programs beside the window. When a widget cannot say what it needs, give `draw.rs` one more option on a node that it has, never a shape with a name.

## The border to Python

Both sides of it change in one commit, since no type holds them together:

| From | To | Where it is read |
|---|---|---|
| a node such as `["t", {options}, pieces]`, made in `crates/furb-client/widgets/window.py` | cells | `Painter` in `draw.rs`. An option that it does not know does nothing and says nothing |
| what a widget asks, by `do(kind, ...)` | an act of the window, or of its face, which takes the words as they came (80; an enum of them in `face.rs` 66: it says a third time what the widget and the face say) | `Window::call`. An unknown kind shows as a line |
| what happened, by `Events::add` | the widgets | `receive` in `crates/furb-client/widgets/window.py`, then each `@on(kind)` |

## What must stay true

- **`face.rs` is the only way between a window and what draws it.** What draws, hides, scrolls or marks stands here once, and a backend measures, paints and hears. So when two backends would need the same lines, they belong here.
- **A width is a number in the unit of the face**, and only its `measure` knows one. A widget counts in columns, so `Room::column` turns each number of a widget into that unit, on its way in and on its way back in what a press says. No code here takes 1 for the width of a sign, and no count of letters is a width.
- A page is rows that can lie over each other, the later one on top, and `Page::line` gives what is seen of one. A row knows its place in the unit, so a float can stand in the middle of a sign, which then shows as a gap.
- **A step that holds a key or a press holds no line of the session.** Only such a step may speak for the person, and `sent.rs` judges it. A pointer that moves, a wheel, a focus and a key that goes up are no act: `Window::said` says which is which.
- **Nothing in the loop waits** but its one `poll`. What takes long runs as a program beside the window.
- **What a face tells after its first frames moves nothing**, such as that it draws images. So `size` goes to the widgets only for another width or height, and `cell` by itself: while one compared the whole `Room`, each new window lost its place, and the page fell by some rows.
- **Hover and selection are drawn here with no step of the widgets**, by the names that the last frame gave to its cells. So they stay fast in any session, and a widget can only choose the colors `over` and `mark`.
- **What must outlive a window stands in its slot before it goes**, by `Slot::keep` in `slot.rs` alone: the state of the widgets, the lines that wait and the page are one file (80). The page in a file of its own (55) spares some 100 KB for each write of a draft, off the loop, and takes a second way to write, to read and to refuse. It tells once why a disk refuses it and tries again. An error of the disk that leaves by `?` ends the window, with the draft that stood in its memory. A newer build takes the place of this process by `exec`, and a fault begins a new sandbox: both find the slot. A snapshot of the widgets with the kits, one for all sessions, makes a start fast. It holds nothing of a session, and each way in must hold without it.
- A file that holds words of a person, such as the draft from his own editor, goes only once the next holder saved them: each step of an opening, such as a link of ssh or a terminal, can end the process, and what stood in memory alone is lost with it.
- Before you look in the code of now for why a window of a person computes or stands still, ask which build it runs: `lsof -p PID | grep -o 'builds/[0-9a-f]*'`. One that took a core for hours had stood six hours on an older build, and the windows of now took a twentieth of it.
- **What waits to go out stands twice on purpose**, in the state of the widgets and in the lines beside it in its file, which `sent.rs` judges (85). One outbox out of those lines (45) saves some 10 lines. But a file that was torn then reads as one whose lines another window took over, so a word of a person is lost with no sign, and a message that waits loses its time: after a restart it stands beside its own row of the log.
- One read of the terminal can hold a press, a drag and the way out, and `moved` runs once after all of them. So what must be told at an end hangs on what the widgets heard last, as `rests` of the pointer, and never on a timer that the next input replaces.
- One layout function alone hides rows, and it says how many.
- A key costs the same in a session of ten messages and of ten thousand.
- After eight hours of use a window answers a key and the wheel as fast as a new one on that session, with at most 1.5 times its memory.
- **What the session says goes to the widgets as it comes** (80). To gather it, for as long as the last step took, into one step (40) was built and measured with a fresh window on a session of 37 agents: the same time to the whole page and the same processor time, also for a window that got little of the processor, since the link brings many lines at once already.
- No sign of control in a text reaches a face: `draw.rs` makes no cell of it. A title, a copy and a status go as they are, so the face takes it out of them.
- A value of one step lives in the arena of that step. `KEY` in `counts.rs` bounds what a key takes from the allocator: `cargo xtask check counts` holds it, and `uv run xtask/check/counts.py key` names the lines that take most.
- **The bytes of the terminal are read by `term.rs` itself** (80). `termina` 0.4 was read for it (30): it drops OSC 7501, the name of the terminal and the buttons at the side of a mouse, names ctrl with a sign otherwise, and has no bound for an end that never comes. `vtparse` tears a paste that holds an escape.
- A window runs the `window.py` of the kits of its own settings, and the session does not tell which ones it has. So a guest reads `team.py` where the owner reads `waits for room`.
