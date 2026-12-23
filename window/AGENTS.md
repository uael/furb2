# window: each widget, in Python that Rust draws

Load the skill `window` before you change what a person sees, and `design-window` before you change what a widget or a kit can do.

- The head of `window.py` lists the doors for a widget. These files name no kit, and `check/apart.py` breaks when they do: what one kit alone shows stands in its own `window.py`.
- The files run in a sandbox and not in the Python of your machine, and all of them at each frame. What reads a file, a clock or a process does nothing here.
- No build: an open window takes a changed file by itself. `check/eye.py` draws it a second after each save.
- A new look needs no Rust. `crates/furb-window` holds only what a widget cannot reach.
