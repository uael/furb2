# crates/furb-window/widgets/: the widgets of furb

Load the skill `window-widget` before you write a widget here, and `window`, `window-feel` and `window-judge` before you change what a person sees or does. What stands below holds only for the code of this folder.

## What stands where

| File | It holds |
|---|---|
| `kernel.py` | the step of the sandbox of a window. It goes on after `crates/furb-agent/interpreter/kernel.py` |
| `window.py` | the doors, the nodes, the state, what comes from the session and what goes out. It draws nothing |
| `widgets.py` | the widgets of the page. `screen` puts them in their order, from `top` to `foot` |
| `side.py` | the column at the right: the agents, how each one stands, and `accounts`, a place that a kit can fill |
| `context.py` | what fills the context, which stands in that column on the rows of the input |
| `reads.py` | what an agent reads, whole or one part of it, in the place of the talk, and each earlier context |
| `palette.py` | what ctrl+p finds: all that a person can do, by a few letters |
| `inner.py` | what a kit asks its own agent, as one row. A kit says better words of its question by `@wrap("inner")` |

- Each other `.py` here is part of the widgets by itself. They run after `widgets.py`, by name, in one space: a name that two files define is that of the later one, with no fault told. The palette had an `opened()` of its own, and each question that a kit asks its own agent raised in the open window. `uv run -q --no-project xtask/check/onename.py` names it in a second (the python3 of macOS cannot read it, and in furb give it `timeout=60`, since with no bound it waited eleven minutes for a place): run it before each play, since one such name made three scenarios red after a wait of minutes. Two cases it does not see. A name that one file gives twice, as a value and as a `def` further down: the later one stands, and the fault of the first shows only as a notice of some seconds. And a `@wrap` below a later `@widget` of the same name: `inner.py` draws each `program` anew, so a wrap of `program` in `widgets.py` shows nothing. Put it into a file that runs after, as `versions.py`, and when a widget shows nothing look at `brought["widget", NAME]` first. A file that means to replace a name reads it first, as `put_in = change`.
- `window.py` knows no widget, `kernel.py` neither. Widgets see a copy of the names of `window.py`, without those that begin with `_`. So `window.py` changes its lists and tables in place, as `notices[:] = ...`: a new value under the old name reaches no widget.
- `show("side")` runs before all others and sets `me.width`. A widget that measures before it gets the width of the last frame.
- What `do()` gets is written as JSON at the end of the step and not at the call, so a change after it goes out too: give it a copy, as `do("keep", {**kept, ...})`.
- What `state()` holds comes back after a restart with its keys sorted, so `x.0.10` stands before `x.0.2`: where the order counts, sort by a value such as `at`. Messages that waited went out in the wrong order for it.
- An ask to people that carries `{"state": ...}` beside its type says how its agent stands, such as paused, and is no question: `questions()` leaves it out and `states(agent)` gives it.
- `look()` asks again only when something draws, and at most each ten seconds. So an answer that a new kit or file made old stays as long as nothing moves on the screen. A widget that misses what must be there by now sets the `at` of that question in `seen` to 0, once, and looks again, as `ready()` does for the model that an agent just took. Until its first answer comes a list has no rows or those of the word before, and a key that was meant for them falls through: `@docs/` with a quick enter went out as a message. So `enter()` asks for `came` in `seen` first.
- No kit has a name here, and nothing here asks whether one is on: give a door, and let the kit use it. `xtask/check/apart.py` holds that.
- What one feature alone needs goes into its kit, with its `window.py`.
- What the session has not told yet is unknown and never none: say "ended" or "no model" of an agent only once `me.known` is set, as `gone()` does. After each link the agents come one by one, and `{"look": k, "agents": true}` gives all of them at once.
- A call whose end the page of the past lacks counts as ended until the session says that it runs, with neither a value nor an error (`guess`). So read `a.value` only once it is there: `a.value[0]` behind `a.end` raised before a person, and no scene shows it yet.
- A piece of a row has two parts or three, the third the name of a press: take it apart as `for s, look_, *on_ in pieces(x)`. The list of agents took two, and one paused agent, whose words hold a press, took the whole side away.
- Which line of a program made a call is asked of `verbs()`, which parses it. A search in its text also finds what a string holds: a change stood under a command that wrote `log.write(` into a file.
- A ground that takes a press, such as a card, lights in patches under the pointer when rows in it have a name of their own. Give it `on="tell NAME"`: the press and the tip of NAME hold, and nothing lights. A text lights as far as its words go, so a row that is one choice gets a `fill`, that of its ground, and lights whole.
- Each screen shows `top`, `input` and `foot`, the first one too: kits wrap these, and a screen without `top` hid the row of a kit and what it says, so six scenarios failed.
- What `window.py` holds by the name of an agent moves in `takes_name()` when that agent takes another name, the keys that begin with it too. So a new table there joins its list, and a kit that keeps something by an agent reads the name from `view.agent` and stores none.
- `home()` is where `esc` leads: a window that was opened on an agent goes back to that one, so write no `"main"` there.

## See your change

`FURB_ROOT=<your tree> target/ready/furb` shows the widgets of your tree in a furb that is built already, so a change of Python never needs a build. An open window takes each save by itself:

| You save | What happens |
|---|---|
| `widgets.py`, `side.py`, `context.py`, `inner.py` | it shows in a quarter of a second, with the draft and the folds. One that does not parse, or raises as it is read, is told in a line, and the version before stays |
| a new file | nothing, until one of the others is saved |
| `window.py`, `kernel.py` | a process beside the window tries it first, then the window begins again. The last page stands until the new one is whole. What stands in `state()` stays, and each view in `dialogs` that is a plain function |

A `window.py` or a `kernel.py` that does not parse changes no window that is open, but a window that opens then does not start. So write such a change in a copy of the tree, or parse it before you save it here.

- **What the window shows before its past is here is `held(name)`**, the part as the last frame drew it. A new part of the page goes through it too, else it blinks at each restart. While a `look()` in it has no answer yet it stands so for up to ten seconds, so ask by `look()` and not by a door of your own. `xtask/check/reload.py` holds that.
- A window that begins anew goes on from the memory of the one before where that stands: no file runs again, and only what the session said since comes in. So what a file does as it is read, such as a timer, it does again by `@on("woken")`, and a `Program` of before hears `None`. Nothing may need that memory.
- A kit that computes without end is off until its text changes. After an `await` of its own that is laid to nobody, and the third such fault in a row ends the window.
- A kill says no word before it, so keep what must outlive one as it changes, by `@on("drawn")`, and not at the end.

## Prove it

In a copy of the tree, which for a change of Python alone is `git clone --local` (3 s, no build) with the furb of `target/ready`: `FURB_ROOT=<copy> FURB_BIN=<the file furb>`, for `xtask/check/eye.py`, `xtask/check/smooth.py` and `xtask/check/window.py` alike. A whole run of `xtask/check/window.py` tells its faults only at its end and between long lines, so write it to a file and search that for `FAULT` and `NOT SEEN` by `grep -a`. Give each run a copy of its own: a second one that made the same copy anew took the files from under the first, and 66 scenarios failed for it. An edit or a merge in that tree while it plays does the same, since the open window takes each save.

`xtask/check/eye.py bed` copies its ROOM whole, with `target`, which is many GB of a folder in which people build: give it a `git clone --local` of that folder.

Whether an open window of a person took a build: `ps -axo pid,tty,command | awk '$2 != "??" && NF == 3 && $3 ~ /furb$/'` gives the windows, and `lsof -a -p PID -d txt -Fn | grep builds/` the build of one. A search of `ps` for `furb` alone also finds each job of each agent. A landing can say that main moved and `target/ready` stays: then no window has it.

A new scenario stands in a file of its own, `xtask/check/scenes/NAME.py`, with `WORDS`, `PLANT` and a function `NAME(w)`, as `markdown.py` there: three landings waited side by side for the one file `xtask/check/window.py`, and each merge met in its line of names. Its `PLANT` is the `window.py` of a kit: one that changed a name behind the widgets, by `inline.__globals__`, was not seen and told nothing, so plant what the law reads, as a row that a `@wrap` draws. A `@widget` of a kit under the name of one of these files is not seen either, and a `PLANT` that raises shows only as `NOT SEEN`: play it once by `xtask/check/eye.py` when it is not. The file has a name that no scenario of `xtask/check/window.py` has. With `BARE = True` each kit is off there: what a command of the core promises is played so, since the flow of `/clear` held for hours while only the kit `rewind` emptied the page. No verb of a kit is there either: begin an agent by `talk("kid", begin={"model": me.model, "given": {"by": me.name}, "source": "", "row": 0})`, or six replies fail and the window asks a person.

`xtask/check/eye.py` imports `xtask/check/window.py` of the tree in which it stands, so an open edit of somebody there that does not run stops each look: start it from a clone.

Give several names as words of their own, `xtask/check/window.py side context`: one that no scenario has ends the whole run with a `KeyError`. Play a red one on a clone of main too, before you seek its cause in your change.

**When a window computes all the time or opens slowly**, `xtask/check/frame.py` names the widget: `keep` writes down what a real session tells a window, and it plays these lines into the widgets of a tree with a profile. `sample` shows only the sandbox. A session at rest shows no such fault: it took a real one with 500 open calls and 16 agents. From a clone, `keep` needs `FURB_BIN` too. A window that is open says itself whether it rests: its `ps -o time=` twice, some seconds apart, and at rest nearly each look of `sample` stands in `poll`. When no widget is to blame, note in a copy each event of `receive()`, each `draw()` and who calls `again()`, with its time, in a `state()` that is set every two seconds and never at each draw: draws with no event between them are steps that nothing asked for. A timer that was due and that only an event let go drew so all the time, and no profile named it.

`cargo xtask check` picks the checks for what you changed. `cargo xtask check window:mouse,rewinds!` plays the scenarios that you name, and with `!` the fault planted for one. A new law of motion goes into `xtask/check/motion.py`, and what a person sees or presses into `xtask/check/window.py`.
