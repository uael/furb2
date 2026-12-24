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

- Each other `.py` here runs after `widgets.py`, by name, in one space. A name that two files define is that of the later one, with no fault told: `uv run -q --no-project xtask/check/onename.py` names it in a second. It does not see a name that one file gives twice, nor a `@wrap` that runs before the `@widget` of the same name, as `program` of `inner.py`: `@wrap("deeds")` in a file `logins.py` was lost to `palette.py`, with no fault told, and the same file as `signin.py` holds.
- Widgets see a copy of the names of `window.py`, without those that begin with `_`. So it changes its lists in place, as `notices[:] = ...`.
- `show("side")` runs first and sets `me.width`.
- `where.skip` counts the empty rows that stand under an end that got shorter, and `me.laid` does not: a bound of the way up made of heights alone stopped the wheel 24 rows before the first one. `me.room` is without them.
- A place that can be pressed may have no call behind it, such as a long line of a program, so a `@tip`, a `@click` and a `menu` of a line ask first whether `calls_at()` is empty: `list index out of range` stood in red in the talk of a person.
- What shuts a list that a press opened is no row of that list, or it scrolls away: `show fewer` stood below 13 hidden rows, and a person found no way back. It stands below the rows that scroll, and its scene plays a window too short for all of them, as `idles.py`.
- What `do()` gets is written at the end of the step: give it a copy.
- `[words(x)] * bool(x)` works `words(x)` out also when nothing is there, and the whole widget then raises: write `*(words(x) for _ in [0] if x)`. The page keeps its last picture under one red row, so a flow that waits for a word still holds: read its image. A `@wrap` that raises so gives what was below it and says nothing where a list takes it: rows that a scene waits for in vain are sought first in a value that is not there.
- What a `@wrap` gets first is a value that is worked out already: `below()` raises, so a planted fault written so is `NOT SEEN`. For the same reason a row that shall not stand is left out in `room()`, before `show()`: a wrap that throws it away has drawn it at each frame.
- On the way from one thing of a row to the next the pointer rests nowhere, and `me.rests` is empty for 0.2 s. What stands only under the pointer, as a cross at the end of a row, stays for half a second after that, or it goes away under the hand and the press meets the row: `pointed()` in `kits/projects/window.py`.
- What `stands(agent)` says is read by the foot, the palette and the side: a word more there took `Done` out of the foot. Search its readers before you change a value that several widgets take.
- What `state()` holds comes back with its keys sorted, `x.0.10` before `x.0.2`: sort by a value such as `at`.
- An ask to people with `{"state": ...}` beside its type is no question: `questions()` leaves it out and `states(agent)` gives it.
- `look()` asks again only when something draws, each ten seconds at most. When what must be there is missing, set the `at` of that question in `seen` to 0, once. Before its first answer a list has no rows, so a key meant for them asks for `came` in `seen` first, as `early()` does: an enter that fell through sent half of a path as a message. The rows of another word never stand for the one that he types now, or the best row changes under his hand.
- No kit has a name here (`xtask/check/apart.py`): give a door. What one feature alone needs goes into its kit. `show("whence", a)` of a widget that nothing here defines gives `None`, so such a door costs no line more, and `@widget("whence")` in a kit fills it.
- What the session has not told yet is unknown and never none: say "ended" of an agent only once `me.known` is set. A call whose end the page lacks counts as ended with neither value nor error, so read `a.value` only once it is there.
- `calls` holds the past of the agent of the page and, of all others, only what came since this window opened. So what is said of another agent over a time, such as its last change, comes from the logs by `look.py` of a kit, and is unknown before that: it said `no result 1h` of agents that had just written.
- A call with no `by` is work of a kit for itself, such as the copy of the files, and lasts longer on a busy machine. What counts, stops or words the work of a person takes `his_work()`: a question said 4 commands or 5 by chance, and a stop ended that copy.
- A piece of a row has two parts or three: `for s, look_, *on_ in pieces(x)`.
- `again()` holds for the next frame alone, and any draw before that time takes it away. So what waits for a moment asks for it in the widget that shows it, at each draw, and not at the press: a press that should come back after 1.5 s stayed away.
- A piece with no press of its own gives the press to the row below it. `short()` takes the blanks in front away, so a name that is set in by them is cut by hand.
- Nothing tells a window that a program came to its end: the `end` of its `reply` is that of the writing. That it went on shows only by a later call of the same program in `programs`, or by a later reply. An answer that a program had long read was drawn as `queued`.
- Which line of a program made a call is asked of `verbs()`, which parses it: a search also finds what a string holds.
- The first word of a press, as `part` in `on="part 3"`, is one for all files too: the later `@click` gets the presses of the other, and a folded part of an answer opened nothing for an hour. `xtask/check/apart.py` names it, and `xtask/check/names.py` a call of a name that you changed, which raises only before a person: play both before a landing.
- A ground that takes a press lights in patches when rows in it have names of their own: give it `on="tell NAME"`. A row that is one choice gets a `fill`, and lights whole.
- Each screen shows `top`, `input` and `foot`, the first one too, since kits wrap these.
- A kit has the names of `window.py` alone. What it needs of a widget here becomes a `@widget` that gives a value, and the kit asks `show("lends", ..)`: a plain def of `widgets.py` raised there only before a person.
- What stands at the right of a row has half of the row at most and is cut at its end, where the time stands: `came_of()` leaves it that place.
- A table in `window.py` by the name of an agent joins the list in `takes_name()`. `home()` is where `esc` leads, and `me.first` the first agent of the session, which can have any name: `"main"` stands in no widget.
- `choose()` finds an option by any letters in it, so no option holds the first word of another one.
- What a word of a command can be, as `resume.words = {"agent": "agent that stands still"}` beside a `@command` here, goes before the `WORDS` of a kit for a command of the same name: `/resume` offered all 36 agents while the kit named the paused ones. A kind that can be empty says so in `none`, as `still_` in `kinds.py`.
- What comes into the draft in one step does not stand in `draft.text` yet: a second chip of that step gives the words before it as `beside` to `taken()`.
- A scene that proves a change of Rust needs a build of its own: with `target/ready` it is red after 90 s.
- A part of the page that can be missing for a moment goes through `held(name)`, or it blinks at each restart (`xtask/check/reload.py`).
- A window that begins anew goes on from the memory of the one before: what a file does as it is read, such as a timer, it does again by `@on("woken")`. Nothing may need that memory, and what must outlive a kill is kept as it changes, by `@on("drawn")`. An event `goes` comes only to a window that ends well: the page of the last window was kept there alone, so after each kill `Loading the session` stood in its place.
- Main may hold no more lines of Python here than it does, and a line over 140 signs counts twice: `python3 -B xtask/check/lines.py` tells the count of your tree, and `HELD` in it the bound. Look before you write a view, since a landing refused one of 44 lines that was played and whole. The way that cost half was one mechanism for the rows that stand once in place of a second list, press and tip beside it.

## See and prove it

- `FURB_ROOT=<your tree> target/ready/furb` shows the widgets of your tree with no build. An open window takes each save in a quarter of a second, a new file with the next save of another one. `window.py` and `kernel.py` begin it anew, so parse them before you save them here.
- Play in a `git clone --local`, with `FURB_ROOT=<copy> FURB_BIN=<a copy of the program>`, and change nothing there meanwhile. A landing that moves `target/ready` under a play empties its screen once.
- A scenario stands in a file of its own, `xtask/check/scenes/NAME.py`, with `WORDS`, `PLANT` and `NAME(w)`. `PLANT` is the `window.py` of a kit: plant what the law reads, as a row that a `@wrap` draws. One that raises shows only as `NOT SEEN`. `BARE = True` takes each kit off, so begin an agent there by `talk("kid", begin={...})`.
- Play a red one on a clone of main before you seek its cause in your change.
- A window that computes all the time: a clone whose `kernel.py` counts by `sys.setprofile` each function with the line of its `def` and its caller for 12 s, and then draws these counts in place of the page, named the line in one run: a sum over all rows of each change, a million a frame, on every agent that had written long files. What a frame says of a text is counted once and kept beside its rows, as `amount()`. `xtask/check/frame.py` names the widget from what a real session tells, `keep` first. When none is to blame, write down who calls `again()`. For a frame that never ends give a clone a `sys.setprofile` in `step()` of its `kernel.py` that raises with the stack after 1.5 million events, and open the session with it: the page then names the function in red. When the window still ends by its fuel and nothing is named, one call of `re` took all of it, which no count of steps sees: `cargo xtask check patterns` names a pattern of which two parts take the same sign, as `(?:\\.|.)*` takes a backslash.
- What a widget works out from a text of the session has a bound by the size of that text, and what a page brings at once is spread over several frames: `difflib` takes the product of all lines that come again, so one long file that an agent wrote ended the window three times in a row, on that agent alone. Lines go through `aligned()`, and the words of a long line are not compared.
