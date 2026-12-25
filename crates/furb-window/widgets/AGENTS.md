# crates/furb-window/widgets/: the widgets of furb

Load `window-widget` before you write a widget, and `window`, `window-feel` and `window-judge` before you change what a person sees or does.

| File | It holds |
|---|---|
| `kernel.py` | the step of the sandbox, after `crates/furb-agent/interpreter/kernel.py` |
| `window.py` | the doors, the nodes, the state, what comes from the session and what goes out. It draws nothing |
| `widgets.py` | the widgets of the page. `screen` puts them in their order, from `top` to `foot` |
| `side.py` | the column at the right: `work`, which a kit gives, the agents, a place for `accounts`, and one for the context |
| `palette.py` | what ctrl+p finds |
| `stopped.py` | what a stop ends, said before and after it |
| `inner.py` | what a kit asks its own agent, as one row, with better words by `@wrap("inner")` |

- Each `.py` here runs after `widgets.py`, by name, in one space: a name that two files define is that of the later one, also a `@wrap` that runs before the `@widget` of its name. `xtask/check/onename.py` names most of them.
- Widgets see a copy of the names of `window.py`, without those that begin with `_`: change its lists in place, `notices[:] = ...`. A kit sees the names of `window.py` alone.
- No kit has a name here: give a door. `show("whence", a)` of a widget that nothing defines gives `None`, and `@widget("whence")` in a kit fills it.
- The first word of a press, as `part` in `on="part 3"`, is one for all files.
- `hints()` puts `show("standing")` at the left of each foot and keeps the last key, the one that closes. At rest the foot shows the offers before `ctrl+p` of `offers` alone.
- `show("side")` runs first and sets `me.width`. Each screen shows `top`, `input` and `foot`, since kits wrap these.
- A `@wrap` gets a value that is worked out already, so `below()` raises. What shall not stand is left out before `show()`. One that raises gives what was below it and says nothing where a list takes it.
- `[words(x)] * bool(x)` works `words(x)` out also when nothing is there: write `*(words(x) for _ in [0] if x)`. So does `f"{hour(x)}" * bool(x)`, which raised for an empty `x` and took the whole side away: write `f".." if x else ""`.
- A piece of a row has two parts or three: `for s, look_, *on_ in pieces(x)`. One with no press gives it to the row below it. `short()` takes the blanks in front away.
- A row that is one choice gets a `fill`, and lights whole. A ground that takes a press and has named rows in it gives them `on="tell NAME"`.
- A place that can be pressed may have no call behind it: ask first whether `calls_at()` is empty.
- What shuts a list that a press opened stands below its rows that scroll, as `show fewer` in `idles.py`.
- Between two things of a row `me.rests` is empty for 0.2 s: what stands only under the pointer stays half a second longer, as `pointed()` in `kits/projects/window.py`.
- `again()` holds for the next frame alone: ask for it in the widget that waits, at each draw. A time that shows minutes asks for the next minute. A part that can be missing for a moment: `held(name)`.
- `where.skip` counts the empty rows under an end that got shorter. `me.laid` and `me.room` do not.
- What `do()` gets is written at the end of the step: give it a copy. What `state()` holds, and what a `Program` prints, comes back with its keys sorted as texts: sort by a value, or send a list.
- `look()` asks again only when something draws, each ten seconds at most. Before its first answer a list has no rows: a key meant for them asks for `came` in `seen` first, as `early()`. Until it comes, rows of the word before that still fit stand, and `stay()` keeps each that he saw at its place.
- What the session has not told yet is unknown and never none: "ended" only once `me.known` is set, and `a.value` only once it is there. Of other agents `calls` holds only what came since this window opened: their past comes by `look.py` of a kit.
- A write that a kit held once leaves a stopped call at its line: `calls_at()` leaves it out.
- A call with no `by` is work of a kit for itself: what counts, stops or words the work of a person takes `his_work()`.
- Nothing tells that a program ended: the `end` of its `reply` is that of the writing. Which line made a call is asked of `verbs()`.
- An ask to people with `{"state": ...}` is no question: `states(agent)` gives it. Search the readers of `stands(agent)` before you change a word in it.
- `home()` is where `esc` leads, and `me.first` the first agent, which can have any name. A table by the name of an agent joins the list in `takes_name()`.
- A row that stands for a call inside of a program bears the name of its line, `line AGENT PROGRAM N`: `open AGENT CALL` folds what no line draws.
- `choose()` finds an option by any letters in it, so no option holds the first word of another one.
- What a word of a command can be stands beside it, as `resume.words = {..}`, and goes before the `WORDS` of a kit. A kind that can be empty says so in `none`.
- What comes into the draft in one step does not stand in `draft.text` yet: `beside` of `taken()`.
- `kits/choose` is on by default and has keys of its own for a question: play `faced()`, `types_()` and `enter()` with it and without.
- A list made anew at each draw holds its lit row by name, as `rows()` of `palette.py`. What puts words into the input asks first whether a draft stands there.
- A file is read once, into a snapshot that each window with the same texts begins from: no session, no size and no state stand then, and `me.now` is 0. So nothing at its top is worked out from `kept`, and what needs them waits for `@on("open")`, which a kit that is read into an open window calls once by itself. What must outlive a kill is kept as it changes, by `@on("drawn")`, since `goes` comes only at a good end.
- Of a view that takes the keys a restart brings back only that it is open and its `on`: what else it knows of the keys stands in `state()`.
- Python here may hold 8,000 lines or as many as main, and a line over 140 signs counts twice: `xtask/check/lines.py` tells your count. For room move a hook into a kit: shorter lines clash. What is new goes into a kit, and a small file here that takes only names of `window.py` can move into one whole, its scenes into its `check.py`.
- What is worked out from a text of the session has a bound by its size and is kept, as `amount()`. Lines go through `aligned()`.
- A walk over the rows of an agent by their numbers has a bound of its own: `calls` holds nothing of an agent whose page is not open.

## See and prove it

- `FURB_ROOT=<your tree> target/ready/furb` shows the widgets of your tree with no build. An open window begins anew with each saved file within 3 s, and goes on where you were. Leave none open so on the session of a person: it would start the next daemon with that `FURB_ROOT`.
- Play in a `git clone --shared --branch main`, since one with `--local` ends in an error while others commit, with a copy of the program as `FURB_BIN`, made after an `rm`, as macOS kills one written over, and change nothing meanwhile. Play a red scene on main first. `xtask/check/scenes/AGENTS.md` says how one is written.
- Before a landing play `names.py`, `onename.py`, `apart.py` and `faces.py` of `xtask/check`, in seconds.
- A window that computes all the time: count first how many steps come and by which events. With 40 agents the 3 frames a second took 20% of a core, and 23 steps that drew nothing 2%. What can wait sets `me.quiet` in `receive()`: rows of a command and an answer equal to the last one draw nothing at once, and `draw()` gives `None`. What depends on nothing but what came is `@still`, and no `@once`. Then `xtask/check/frame.py` names the widget. Else give a clone a `sys.setprofile` in `step()` of its `kernel.py`: it counts by function for 12 s, or raises with the stack after 1.5 million events. When the fuel still ends it and nothing is named, it is one pattern of `re`: `cargo xtask check patterns`.
