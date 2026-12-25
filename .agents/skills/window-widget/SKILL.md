---
name: window-widget
description: Use before you write or change code of the window of furb, such as crates/furb-window/widgets/*.py or the window.py of a kit, for a widget, a view, a row, a key, a press, a menu, a tip, a command, a dialog or a state that outlives a restart.
---

# A widget of the window

Read `window` first for what it should look like, and see each change by `window-judge`.
`ran/window.py` in the folder of this skill is a whole view in some 130 lines, with each door that a view needs. Read it before you write one, and begin a view from a copy of it. The head of `crates/furb-window/widgets/window.py` lists the doors, and its code is short: read the function that you call.

## Where it goes

| You want | You write |
|---|---|
| a fact in a row that exists | `@wrap("top")`, and put a piece into the node that you get |
| a row beside a part | `@wrap("requests")`, which gives `column(below, text(...))` |
| a word beside who reads him, the model and the effort, as for a mode | `@wrap("steers")`, with `(below, agent, person)`: `[*below, ("   ", ""), ("plan", "accent", "plan")]`, and `person` is empty when an agent reads him |
| more in what he sends, as it leaves | `@wrap("says")`, with `(below, said)`: give `{**(below or said), "say": words}` |
| the look of one kind of call | `@widget("call <kind>")`, with `(a, named=False, whole=False)` |
| words for a question that your kit asks its own agent | `@wrap("inner")`, with `(below, a, whole=False)`: the pieces of its one row, and what a press opens |
| no trace of what your kit does for itself | `@wrap("hides")`, which says yes for those calls |
| a view of its own | `@wrap("room")`, `@wrap("input")` and `@wrap("foot")` while a function of yours stands in `dialogs` |
| a question to this person | `await choose(title, options)`, `await sure(title)`, `await ask(title, text, lines=True)` for a text that he changes in several rows, each `None` after esc. What he wrote with spaces in it goes to a command as a plain argument, as `/progress id=wish1 ['Paint it']`, since `key=value` takes one word |
| names that a sign completes | `@complete("#")` |
| offer your command by the name that it has in other programs | `known_as("spending", "usage", "cost")` |
| an account or a limit in the side | `@wrap("accounts")`, with `(below, wide)`: `[*(below or []), (name, note, span, share, press)]`. While `me.beside` the side tells it, so your foot says nothing |
| a list of what your kit has, to find by a word and to turn on or off | `@wrap("deeds")` with `deed(name, does, about=.., group="Skills", rare=True, stays=True, says=("turn on", "mention"), also=..)`, then `show("lists", "Skills", "Search skills")` in your command, as `kits/skills/window.py` |
| a thing that ctrl+p finds, or better words for a command of yours | `@wrap("deeds")`, which gives a list of `deed(...)` |

What only one kit needs stands in that kit. `crates/furb-window/widgets/AGENTS.md` says what holds for the widgets of furb itself.

## A widget is a function of what is known now

It gets nothing but its item, reads the session, and gives a node. It keeps no copy of the session, for the next frame asks again.

- `calls` holds each `Call` by `(agent, name)`: `kind`, `words`, `at`, `end`, `value`, `error`, `lasted`. The value of a `bash` is `[code, text]`, that of a `read` is the text. `live[agent, name].text` is what one that runs wrote so far.
- `items` is what the room shows now, `every` is all of it. `agents`, `running()`, `questions()` and `living()` say who is there. `me` holds `width`, the columns that the side leaves, `height`, `now` and `linked`.
- The row of an act shows the last line that its command wrote, while it runs too, when that has 48 signs at most. A longer one shows as `1 line`. So what a program of a kit must tell the person in that row is short.
- `look(files=[...])` gives files of the session as they were last seen, and draws again once they come. Before that it gives `[]`, so tell "not here yet" from "none". What a press depends on is looked at when the thing that he can press is drawn, and not at the press: one that came first found `[]` and only opened its view, in 4 of 6 runs on a busy machine.
- `look(kit="git", said={"cwd": folder})` gives what the program `look.py` of that kit says on the machine of the session, `{"why": ...}` when it failed, and `None` before it came. While the window draws it is asked again after 10 seconds, and `kits/git/window.py` shows how to ask sooner after a command, or later of a program that needs the network.
- A `look()` in the first frames holds the page of a new window until it was answered, ten seconds at most. Ask in `@on("drawn")` for what the page does not need to stand.
- Name a thing by what it is, as `f"{a.agent} {a.name}"`, and never by its place in a list. Older entries come in before the others at any moment, and a place then names something else.

## Nodes

```python
text("cargo test", lead=("✓ ", "dim"), right=["  ", ("exit 1", "warn"), (f"{'6s':>8}", "faint")], cut=True, char=True, fill="mark", on="ran main bash12")
```

| Option of `text` | What it does |
|---|---|
| `lead` | stands before the first row and indents those after it. `aside` in its style keeps it out of a copy |
| `right` | stands at the end of the first row. The text gives way to it and can touch it, so begin it with two spaces. It gets half of the row at most and is cut after that: fill the text with blanks by `ljust` where the end matters more |
| `cut=True` | one row, with `…` where it was cut. Without it the text wraps at words, and with `char=True` anywhere, as code does |
| `most=4` | at most so many rows, of which one says how many are hidden. `tail=True` keeps the last ones |
| `measure=READS` | wraps at that many columns, for prose |
| `fill`, `on` | the ground of the whole row, and the name that a press on it has |
| `rest=("─", "line")` | fills what is free before `right` |

- A piece is a text, a `(text, style)` or a `(text, style, on)`, so one row can hold several things to press. In these the home of the machine of the session shows as `~`. A list `[text, style]` shows what it holds: give code and the output of a command so, and what he copies stays whole. All cells with one name light together, so give the whole row one name, and a second name only to a second act, as `■ stop`.
- `row(text(..., w=20), text(..., grow=True))` puts widgets side by side. Give a column of a table its `w`, or each row has other columns.
- `plate(x, "fill", edge="bar", style="you")` is a card, `plate(x, "float", soft=False)` a menu, `box(x, title=...)` a frame, `paged(x)` a view, `middle(x)` the center.
- `edit(value, caret, hint=..., most=...)` goes to Rust as it is: its `lead` must be `pieces(("› ", "warn"))`, since a bare pair shows nothing.
- `markdown(said)`, `python(code)`, `inline(line)` and `table(rows)` stand ready. What they give is kept for the next frame, so make a changed copy of such a node: a time that was put into one in place stood there twice. Text from a command goes through `plain()`, which takes out the signs that steer a terminal.
- Give `python()` the whole statement and cut the pieces after it: a text that was cut first colors all that follows it wrong.
- A sign can take two columns, so `len()` is no width. Let `w`, `cut` and `right` do it.
- `column` gives what is left of the height to its one `feed` or `middle`. With too little room it cuts its tallest part. So a view counts its rows itself, and ends with `middle("")`:

```python
high = max(3, me.height - 9)  # what the top, the head, the foot and the least of middle("") leave
return column(paged(column(head, "", *[one(a) for a in rows[first:first + high]])), middle(""))
```

## A view that takes the keys

- It is open while its function stands in `dialogs`. The newest one gets each key as `panel(name, *x)`: a typed text comes as `("type", "a")`, a key that is held as `("type", "jjj")` at once, a press as `("click", "ran main bash12")`. What it does not know does nothing, so no letter falls into the draft behind it.
- A plain function that stands in `dialogs` comes back over a new version of its file, a restart and a kill, by its name. What it shows must stand in `state()`, or set `panel.lasts = False`. A function made inside another one, or an `await choose(...)`, does not come back, so a newer build waits while one is open.
- `esc` takes one step back, and `dialogs.remove(panel)` is the last one.
- Keep the first row that shows as a state, and move it only when the chosen row would leave the screen. A window that centers the chosen row moves each row at each key, and the second press meets another thing.
- What your kit adds to the foot of the page stays away while anything stands in `dialogs`: at 64 columns the limits of the accounts pushed the keys of a list out of it.
- The foot: when `me.tip` is set, give the foot below, which tells it. Each key there is a piece with `on="key enter"`, so it is a button.
- These names have an act already: `link ADDRESS` opens it in the browser, `file PATH` with its program, and `open AGENT CALL` folds a call. A pull request named `open https://…` was a press that did nothing.
- `@click("ran")`, `@tip("ran")`, `@menu("ran")` and `@wheel("ran")` hear each thing whose name begins with that word, and get the rest of it. `@wheel` alone gets no name but the rows, below zero upward, as `def _(rows)`. `on="tell ran"` takes the wheel and a tip, and no press.
- One step can hold many keys and turns of the wheel, and nothing is drawn between them. So a function that moves by what the last frame measured writes the new place into that measure too: 40 turns moved a text by one, and 40 of `pagedown` opened a view 40 times.

## State

| It holds | Where | It lives |
|---|---|---|
| what he chose, folded, wrote | `own = state("ran", on="", open=False)` | through a new version of the file, a restart and a kill |
| what is computed again | `cache = types.SimpleNamespace(key=None, rows=[])`, and an attribute that you put on a `Call` or an `Item`, which lives as long as the window | until the file changes |

What the agent of your kit holds, such as a mode or a bound, reaches each window as one open call of `agent.py`: `a = call("ask", "@people", "None", words, [{"state": NAME, "goes": True}])` with your values beside these two, then `a.by = None`, or its ask waits for it and the agent is asked no more. `posture(a.words)` gives that dict here. `goes` says that the agent works on. When it changes, end the old call and make a new one, as `_tell` in `kits/ceiling/agent.py`.
In the first frames after a restart `calls` is still empty, so nothing seems to be open: empty no state there. A card that cleared the numbers of its questions in that frame came back without its keys, in 2 of 2 plays.
Each part of the state is changed by functions of one file alone, so one search finds what an event changes. `state()` holds what JSON can, and is kept once an attribute gets another value: `own.shut = [*own.shut, path]` is kept, and `own.shut.append(path)` is not. A field that a new version adds comes with its first value.
A dict that `@on("line")` fills is empty after each save of the file, since no line comes twice. So take what was said from `calls`, `asked` and `orders`: an effect of row 12 is the call `answer12` or `forget12`, with its words.

## What it says for him

`send(say=..., to=agent)`, `send(command="/stop bash12", to=agent)`, `send(stop=name, to=agent)` and `send(answer=name, to=agent, value=...)` speak in his name. The window lets such a line out only in the step of a key or a press of his, and refuses it from a timer, from a line of the session or from a first draw. An `await choose(...)` goes on in the step of his answer, so a `send` after it goes out. For words that come after the key, `later = promise(...)` in that step, then `later("words")`.
What he does right behind an act of his is judged by what he sent, and not by what the session has confirmed: `/resume` a moment after a stop said that nothing was stopped, in 2 of 3 runs on a busy machine, since the end of the command had not come back.
Each act of a person is one function, named by what he wants: its press, its key and its command all call that one.
Before you change words, look for each old one in all of the repository, by one search and not one for each: a check waits for it, `window.py` compares it with what a program of its kit printed, and a short word in quotes can also be a key of `state()` or an attribute, as `answers`, `marks` and `put by` were. Such a one stays, or what it is compared with changes in the same landing.
A command of your kit's `agent.py` does what the session must do. The widget sends the command and shows what comes back, by `@on("told")`.
A command of `window.py` hides the one of `agent.py` with the same name, and its signature gives the words that complete. So give it the same words, `def schedule(*what, every="", off="")`: with some it sends the line on, and with none it opens the view. With `line=""` nothing completed any more.
An agent gives a command of your window too, by `say("/changes", about="/")`, with no key of his. There `me.acting` is false, a `send` is refused, and its words land in his input: the view of the changes said "looks at what changed" for ever. So a command that asks the session for something shows then what stands already, and says which key looks. `xtask/check/doors.py NAME` plays it by each door. A question that it opens so takes no key of his before tab or a click, and what comes in does not move the place where he reads: a check presses tab before esc there, and ctrl+end before it seeks the newest row.

## What a frame costs

All widgets run again at each key, each move of the wheel, each second and each turn of a spinner, in a sandbox slower than your Python. All of them together have the time that `window-feel` gives to what follows the hand, in a session of some thousand calls.

- Compute from all calls only when one came or ended:

```python
key = len(calls), len(running())
if key != cache.key: cache.key, cache.rows = key, sorted(...)
```

- What many widgets ask in one frame, such as what runs, is worked out once in it: put `@once` on a function that takes no words. Multiply before you write a filter with `show()` in it: agents, times calls, times the kits that have a say. The list of the agents asked each kit whether to hide each open call, twice for each agent: 14,750 questions and 290 ms for one frame, and 11 ms with `@once`.
- **No frame reads the whole of a text that a call wrote, printed or gave.** What has ended changes no more, so put `@lasting` on a function of a call: it is worked out anew only when something came to that call. `short()` cuts before it reads. A widget that compared all that a program printed with all that its calls gave held a core at 96 % and made each key wait: 27.8 ms a frame, and 1.9 once it was kept.
- The first draw of a thing counts too, for a turn of the wheel brings it: 1,290 million instructions where the bound is 200. Do not seek a line within a long text, `line in text`, but its words in a set of the words of that text, and only for the lines that show. A median over many turns hides such a one, so look at each turn alone.
- Draw only the rows that fit. Slice the list first, then make the nodes.
- `again(1 - me.now % 1)` draws at the next second, for seconds that show, and only while something runs. `spin()` of `widgets.py` asks for the next turn itself. A kit does not see the names of that file, so it writes one of its own from `again(0.12)`, as `kits/git/window.py` does. A widget that calls `again()` with nothing to show keeps a core busy all night. It holds for this step alone, since each step begins with none: in `@on` keep the hour in your state, and let the widget call `again()` until then.
- Work on a long text, such as a diff, once for each text, by `functools.lru_cache` or a dict under the name of its call.

## A wrap meets other kits

- `below` can be `None`, and another kit can have made it something else. Look at `below[0]` before you go into it, and give it back untouched when it is not what you know.
- The foot is a `row` of keys, and one `text` only while the pointer tells something. Its last cell is the free one, and who adds at the right takes that away: end a foot of your own with `text("")`, or its last key goes, such as `esc`. The foot shows its keys in order as long as they fit, so an offer that matters goes before `below`: one behind it was right in the code and never seen beside a command that ran. What `@wrap("counts")` adds goes first of all: at 66 columns it is gone as soon as something runs, so a word about work stands in `top` there. What you add at its right is a `text(..., w=...)` of its own after a `text("", grow=True)`, since `right` of a cell in a row gets only what that cell has. A kit that asked for a `text` there showed nothing for days, and no check saw it: seek its words in the real window.
- To change a node inside, search it by its kind and its value, as the node `"e"` whose value is the draft, and never by its place: a new frame around the input hid the words of a kit that counted places.
- What you add to a row takes room from it. At 60 columns, leave it out.
- A fault in a widget shows as a line and the part below stands in. It says the line of your file: read it in the images, since the window goes on.

## Its check

A kit holds what a person must be able to do in `WINDOWS` of its `check.py`: a name to the program of the model and a function that gets the window. `cargo xtask check window:<name>` plays it, and `window:<name>!` with its planted fault alone. Play both: a scenario that is broken itself holds under `!`, as one did for hours whose words never came.
Play `cargo xtask check names` before the first scenario, 3 s. A kit sees the names of `window.py` alone, so a name of `widgets.py`, such as `draft` for `state("draft")`, raises. When an agent gives the command, the row that says so is gone after 8 s, and the scenario tells only of words that did not come: that cost six runs.

```python
def ran(w):
  """A command stands in /ran with how it ended, and a press shows what it wrote."""
  w.until("to main +script"); w.type("go\r"); w.until("It is done")
  w.type("/ran\r"); w.until("✗ echo wrong.*exit 3")
  w.press(*w.find("echo wrong")); w.until("(?m)^ +wrong$")
  w.type("\x1b\x1b"); w.until("It is done")
WINDOWS = {"ran": ('await bash("echo wrong; exit 3", ok=(0, 3))\nsay("It is done.")', ran)}
```

A scenario that changes the script of the model by `replace` asserts first that the old words stand there once: that script moved on, two kits then told no price in silence, and each waited 90 s for words that could not come.
A kit that is off, another size or a stand-in on the `PATH` come before the window opens again: `w.kill()`, change `w.base / "home/furb.toml"`, `w.size` and `w.env`, then `w.open()`, as `in_a_pane` in `kits/rex/check.py` does.
The daemon outlives `w.kill()` and keeps its environment, so after a change of `w.env` that a command must see, call `w.daemon()` too, before `w.open()`. Without it the `BROWSER` of a scenario was not heard, and each run opened its page in the true browser of the person. Assert that nothing came before the stand-in was let go.
A scenario that needs files of a person gives them as a third part, `{"path below home": text}`, and gets a `HOME` of its own, `w.base / "person"`. So does one whose kit keeps something in the state of the person, by `{".keep": ""}`: without it the scenario shares `~/.local/state` with the real sessions of this machine, and one of them took what it had just seen away.
What `state()` keeps goes to the disk a moment later: `w.rest(1.5)` before a `w.kill()` that it must outlive.
After `w.type("\x1b")` wait until the view is gone before you type on: an `esc` with a letter right behind it is `alt` and that letter, so the view stays and takes all that follows. `until()` seeks in rows without the blanks at their end, and `find()` in rows with them, so a `$` never fits there. From 110 columns on the side stands in the same rows as the room and the input: a row does not end with the last word of the page.
Seek what only the wanted state draws, since a program shows its own lines while it is written and while it runs: what an agent said is found by `\n    words`, for in the program they stand behind a line number. `find()` takes the first row that fits, so `writer +\d` finds the message `/start_agent writer` with its hour before the row of the agent. In a wide window the list stands beside the room, and the top no longer says `2 agents`. `to main +script` in the input says that the window is ready. See the check fail once, with the act that it holds taken out.
A kit also has a `kit.toml` with `about` and `default`. The skill `kits` says the rest.
