# crates/furb-window/widgets/: the widgets of furb

Load `window-widget` before you write a widget, and `window`, `window-feel` and `window-judge` before you change what a person sees or does.

| File | It holds |
|---|---|
| `kernel.py` | the step of the sandbox of a window, after `crates/furb-agent/interpreter/kernel.py` |
| `window.py` | the doors, the nodes, the state, what comes from the session and what goes out. It draws nothing |
| `widgets.py` | the widgets of the page. `screen` puts them in their order, from `top` to `foot` |
| `side.py`, `context.py` | the column at the right: the agents, a place for `accounts`, and what fills the context |
| `work.py` | the list at the top of that column: what he asked for, how far each thing is, and why nobody works. A kit gives the rows by `@wrap("wanted")` |
| `reads.py` | what an agent reads, in the place of the talk |
| `palette.py` | what ctrl+p finds |
| `sessions.py` | the other sessions of this machine, in ctrl+p, behind `/sessions` and on the first screen. `do("session", id)` at a key goes there in this terminal |
| `stopped.py`, `heard.py` | what a stop ends, said before and after it, and whether an agent has read his answer |
| `unread.py` | which agent said something that he has not looked at yet, and the title of the tab of his terminal |
| `inner.py` | what a kit asks its own agent, as one row, with better words by `@wrap("inner")` |

- Each other `.py` here runs after `widgets.py`, by name, in one space. A name that two files define is that of the later one, with no fault told: `uv run -q --no-project xtask/check/onename.py` names it in a second. It does not see a name that one file gives twice, nor a `@wrap` below a later `@widget` of the same name, as `program` of `inner.py`.
- Widgets see a copy of the names of `window.py`, without those that begin with `_`. So it changes its lists in place, as `notices[:] = ...`.
- `show("side")` runs first and sets `me.width`.
- What `do()` gets is written at the end of the step: give it a copy.
- What `state()` holds comes back with its keys sorted, `x.0.10` before `x.0.2`: sort by a value such as `at`.
- An ask to people with `{"state": ...}` beside its type is no question: `questions()` leaves it out and `states(agent)` gives it.
- `look()` asks again only when something draws, each ten seconds at most. When what must be there is missing, set the `at` of that question in `seen` to 0, once. Before its first answer a list has no rows, so a key meant for them asks for `came` in `seen` first, as `early()` does: an enter that fell through sent half of a path as a message. The rows of another word never stand for the one that he types now, or the best row changes under his hand.
- No kit has a name here (`xtask/check/apart.py`): give a door. What one feature alone needs goes into its kit.
- What the session has not told yet is unknown and never none: say "ended" of an agent only once `me.known` is set. A call whose end the page lacks counts as ended with neither value nor error, so read `a.value` only once it is there.
- `calls` holds the past of the agent of the page and, of all others, only what came since this window opened. So what is said of another agent over a time, such as its last change, comes from the logs by `look.py` of a kit, and is unknown before that: it said `no result 1h` of agents that had just written.
- A piece of a row has two parts or three: `for s, look_, *on_ in pieces(x)`.
- Which line of a program made a call is asked of `verbs()`, which parses it: a search also finds what a string holds.
- A ground that takes a press lights in patches when rows in it have names of their own: give it `on="tell NAME"`. A row that is one choice gets a `fill`, and lights whole.
- Each screen shows `top`, `input` and `foot`, the first one too, since kits wrap these.
- A table in `window.py` by the name of an agent joins the list in `takes_name()`. `home()` is where `esc` leads, never `"main"`.
- `choose()` finds an option by any letters in it, so no option holds the first word of another one.
- What comes into the draft in one step does not stand in `draft.text` yet: a second chip of that step gives the words before it as `beside` to `taken()`.
- A scene that proves a change of Rust needs a build of its own: with `target/ready` it is red after 90 s.
- A part of the page that can be missing for a moment goes through `held(name)`, or it blinks at each restart (`xtask/check/reload.py`).
- A window that begins anew goes on from the memory of the one before: what a file does as it is read, such as a timer, it does again by `@on("woken")`. Nothing may need that memory, and what must outlive a kill is kept as it changes, by `@on("drawn")`. An event `goes` comes only to a window that ends well: the page of the last window was kept there alone, so after each kill `Loading the session` stood in its place.

## See and prove it

- `FURB_ROOT=<your tree> target/ready/furb` shows the widgets of your tree with no build. An open window takes each save in a quarter of a second, a new file with the next save of another one. `window.py` and `kernel.py` begin it anew, so parse them before you save them here.
- Play in a `git clone --local`, with `FURB_ROOT=<copy> FURB_BIN=<a copy of the program>`, and change nothing there meanwhile. A landing that moves `target/ready` under a play empties its screen once.
- A scenario stands in a file of its own, `xtask/check/scenes/NAME.py`, with `WORDS`, `PLANT` and `NAME(w)`. `PLANT` is the `window.py` of a kit: plant what the law reads, as a row that a `@wrap` draws. One that raises shows only as `NOT SEEN`. `BARE = True` takes each kit off, so begin an agent there by `talk("kid", begin={...})`.
- Play a red one on a clone of main before you seek its cause in your change.
- A window that computes all the time: `xtask/check/frame.py` names the widget from what a real session tells, `keep` first. When none is to blame, write down who calls `again()`.
