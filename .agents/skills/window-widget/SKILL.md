---
name: window-widget
description: Use before you write or change code of the window of furb, such as crates/furb-window/widgets/*.py or the window.py of a kit, for a widget, a view, a row, a key, a press, a menu, a tip, a command, a dialog or a state that outlives a restart.
---

# A widget of the window

Read `window` first for what it should look like, and see each change by `window-judge`.
`ran/window.py` in the folder of this skill is a whole view in some 85 lines, with each door that a view needs. Read it before you write one, and begin a view from a copy of it. `furb://kits/README.md` lists every door, part, event and node. Read the function that you call in `crates/furb-window/widgets/window.py`.

## Where it goes

Put a fact into a row that exists before you add a row, and a row beside a part before you make a view. A view of its own is one class, a `View`. What he chooses or does something in has a `sheet()`, which gives `sheet(title, *rows, count=, told=, field=)`: a plate over the page with `esc ×`, some 13 rows less than the screen and 8 columns less than the page. What is read for long has a `room()` in place of the page. Move an older `@wrap` of `room`, `input` and `foot` when you change one. For these a door alone does not say how:

- What he wrote with spaces in it goes to a command as a plain argument, as `/progress id=wish1 ['Paint it']`, since `key=value` takes one word.
- While `me.beside` the side tells the accounts, so your foot says nothing of them.
- Another way out for his draft, as a key that sends it later: a flag of yours, `press("enter")`, and `@wrap("says")` that turns `say` into a `command` while the flag is set, so the chips, the history and the name in front go as by enter. `emit("fill", words)` brings such a text back with its chips, as `kits/shortcuts/window.py`.
- What he can bring back goes into his past by `keeps(whole(draft.text))`, with `/run ` before it for Python: `draft.text` alone holds the label of a paste, and the next paste takes the text behind it. A message that comes back names the agent for which it was.
- To move the page to a thing: `state("places")[view.agent] = [key, rows below the screen]`, then `emit("shows", view.agent)`, and once more after `laid`, since a height that was never drawn is a guess, as `kits/shortcuts/window.py`.
- A list of what your kit has, to find by a word and to turn on or off, is `@wrap("deeds")` with `deed(name, does, about=.., group="Skills", rare=True, stays=True, says=("turn on", "mention"), also=..)`, then `show("lists", "Skills", "Search skills")` in your command, as `kits/skills/window.py`. That list ends when he presses a row that asks him by `choose()`, and when a kit goes on or off: keep in `state()` that it is open and its words, and open it again in `@on("drawn")`.

- What a press opens below its row: `show("hold", KEY)`, with the key of its item, keeps that row in place. With `where.at` as `None` the page is at its end, so set only `me.dirty`, or what opened lies below the screen, as `stays()` in `kits/bindings/window.py`.
- The first page, before any word was said, draws `welcome` and no `dialog`: what must show there too, such as how far a beginning is, goes into both, as `begins_` in `kits/demo/window.py`.

What only one kit needs stands in that kit. `crates/furb-window/widgets/AGENTS.md` says what holds for the widgets of furb itself.

## A widget is a function of what is known now

It gets nothing but its item, reads the session, and gives a node. It keeps no copy of the session, for the next frame asks again.

- The `value` of a `bash` in `calls` is `[code, text]`, that of a `read` is the text. `me.commands[agent]` holds each verb of furb and its kits, with its words, their defaults and its docstring, so no program has to read `agent.py` for them.
- `items` is what the room shows now, `every` is all of it. `me.width` is the columns that the side leaves.
- The row of an act shows the last line that its command wrote, while it runs too, when that has 48 signs at most. A longer one shows as `1 line`. So what a program of a kit must tell the person in that row is short.
- `look(files=[...])` gives `[]` before the files come, so tell "not here yet" from "none" by `"came" in seen[json.dumps({..})]`. Why a file did not come, as gone or too large, says `do("send", {"look": "why PATH", "bytes": PATH, "known": ""})` to an `@on("line")` of yours, as `kits/reader/window.py`: `look(bytes=..)` hears nothing, since the window keeps such an answer for its images. What a press depends on is looked at when the thing that he can press is drawn, and not at the press.
- `look(kit="git", said={...})` gives `{"why": ...}` when `look.py` failed, and `None` before it came. While the window draws it is asked again after 10 seconds, and `kits/git/window.py` shows how to ask sooner after a command, or later of a program that needs the network.
- To ask a `look()` again after a command, give its entry in `seen` `at = 0` and never `pop` it: a key that he presses before the answer then finds `None` and raises, and behind a sheet the notice of that shows nowhere. What an open page of yours knows stands in `state()` too, since each kit that goes on or off begins the widgets anew, and until the answer the page has no key.
- A `look()` in the first frames holds the page of a new window until it was answered, ten seconds at most. Ask in `@on("drawn")` for what the page does not need to stand.
- Name a thing by what it is, as `f"{a.agent} {a.name}"`, and never by its place in a list. Older entries come in before the others at any moment, and a place then names something else.

## Nodes

```python
text("cargo test", lead=icon("done"), right=["  ", ("exit 1", "warn"), (f"{'6s':>8}", "faint")], cut=True, role="code", fill="mark", on="ran main bash12")
```

- `aside` in the style of a `lead` keeps it out of a copy. The text gives way to `right` and can touch it, so begin that with two spaces. It gets half of the row at most and is cut after that: fill the text with blanks by `ljust` where the end matters more.
- One row can hold several things to press, each a piece of its own. Give code and the output of a command as `[text, style]`, so what he copies stays whole. All cells with one name light together, so give the whole row one name, and a second name only to a second act, as `■ stop`.
- Give a column of a table its `w`, or each row has other columns.
- `plate(x, "fill", edge="bar", style="you")` is a card, `plate(x, "float", soft=False)` a menu.
- The `lead` of an `edit` must be `pieces(("› ", "warn"))`: a bare pair shows nothing.
- What `markdown`, `python`, `inline` and `table` give is kept for the next frame, so make a changed copy of such a node: a time that was put into one in place stood there twice. Text from a command goes through `plain()`, which takes out the signs that steer a terminal.
- `middle("")` keeps three rows free as soon as a page is too high, so a `room()` that fills the screen to its foot counts its rows to `me.height - 6`, pads with `text()` and has more than one part, as `kits/reader/window.py`. Only while `me.shown.get("questions")` or `me.shown.get("runs")` stands does it need those three: `me.held` is the page of the window before. `text("")` holds an empty piece, and `text()` holds none.
- Give `python()` the whole statement and cut the pieces after it: a text that was cut first colors all that follows it wrong.
- A sign can take two columns, so `len()` is no width. Let `w`, `cut` and `right` do it.
- `column` gives what is left of the height to its one `feed` or `middle`. With too little room it cuts its tallest part. So a view counts its rows itself, and ends with `middle("")`:

```python
high = max(3, me.height - (11 if state("draft").text else 9))  # what the top, the head, the foot and the least of middle("") leave, and the row that says that his draft waits
return column(paged(column(head, "", *[one(a) for a in rows[first:first + high]])), middle(""))
```

## A view that takes the keys

- `show()` lays the `sheet()`, `room()`, `input()` and `foot()` of the view that stands over all wraps, so a `@wrap("sheet")` or a planted fault in one never runs, and its scene is `NOT SEEN`. Plant `Dialog.sheet = lambda self: None`.
- The answer to a command of your view stands in the talk behind the sheet, so a refusal looks like a press that did nothing. Keep its words from `@on("told")`, and when `@on("ran")` says that it failed, show them at the row that he pressed. A verb that does several things raises `Refused` when none was done, or `ran` calls it done.
- Behind a sheet the talk stands still, so a scene that asks whether a word is on the page finds it there too: seek the words with what only the sheet has beside them.
- The newest view gets each key, and one that is held as one press. What it does not know does nothing, so no letter falls into the draft behind it. What an agent opens goes under the view and the draft of the person, by `Stack` of `window.py`: set no `on` yourself.
- A view comes back over a new version of its file, a restart and a kill, by the name of its class at the top of your file. What it shows must stand in `state()`, or set `lasts = False`. A function made inside another one, or an `await choose(...)`, does not come back, so a newer build waits while one is open. A view that is a function says `NAME.lasts = True` for that.
- `esc` takes one step back, by an `end()` of yours that ends with `super().end()`, and `back` is its word in the foot.
- Keep the first row that shows as a state, and move it only when the chosen row would leave the screen. Else the second press meets another thing.
- What your kit adds to the foot of the page stays away while anything stands in `dialogs`: at 64 columns the limits of the accounts pushed the keys of a list out of it.
- A view of a long text pages it by `show("heights", nodes, wide)` and `show("part of", node, wide, lo, hi)`, and draws only the parts in sight, as `kits/reader/window.py`. A name of a key is a word, `pagedown` or `up`: `faces.py` refuses an arrow in a new kit.
- The foot of a `View` comes from its `keys()`, each key a button, and a tip takes its place. A `foot()` of your own gives `hints(...)`. A key with no word works and stays out of the foot, so all keys stand in that list, before `k`, `j` and `q` of each `View`.
- Behind a question no sheet is drawn, and a press on a `@click` still reaches your view: what goes on stands in `@on("drawn")`, and `name == "click"` in your `__call__` takes one that must wait.
- `link`, `file`, `key` and `open` have an act already.
- `@wheel` alone gets no name but the rows, below zero upward, as `def _(rows)`. `on="tell ran"` takes the wheel and a tip, and no press.
- One step can hold many keys and turns of the wheel, and nothing is drawn between them. So a function that moves by what the last frame measured writes the new place into that measure too.

## State

| It holds | Where | It lives |
|---|---|---|
| what he chose, folded, wrote | `own = state("ran", on="", open=False)` | through a new version of the file, a restart and a kill |
| what is computed again | `cache = types.SimpleNamespace(key=None, rows=[])`, and an attribute that you put on a `Call` or an `Item`, which lives as long as the window | until the file changes |

The window of a kit has no `settings`: a value stands in `me.config["keys"]`, by its `key`, and `send(command="/config KEY VALUE", to=me.first)` sets it for each window. That takes a moment, so what he chose stands by your own state until then, as `now_` in `kits/theme/window.py`.
What the agent of your kit holds, such as a mode or a bound, reaches each window as one open call to `@people`, as `_tell` in `kits/spending/agent.py`: put your values beside `state` and `goes`, which says that the agent works on. Without `a.by = None` its ask waits for it, and the agent is asked no more. `posture(a.words)` gives that dict here. When it changes, end the old call and make a new one.
In the first frames after a restart `calls` is still empty, so nothing seems to be open: empty no state there. `me.who` and `me.commands` are empty as long: until `me.whole` show what the last frame knew, kept in `state()` by `@on("drawn")`.
Each part of the state is changed by functions of one file alone, so one search finds what an event changes. `state()` holds what JSON can, and is kept once an attribute gets another value: `own.shut = [*own.shut, path]` is kept, and `own.shut.append(path)` is not. A field that a new version adds comes with its first value. That a name stands in `kept` says only that its file was read: whether a view is open is asked of `dialogs`. Once the settings were a kit, their state always stood, and each question to a person shrank to one row while he wrote.
A dict that `@on("line")` fills is empty after each save of the file, since no line comes twice. So take what was said from `calls`, `asked` and `orders`: an effect of row 12 is the call `answer12` or `forget12`, with its words.

## What it says for him

The window lets a `send()` out only in the step of a key or a press of his, and refuses it from a timer, from a line of the session or from a first draw. An `await choose(...)` goes on in the step of his answer, so a `send` after it goes out. For words that come after the key, `later = promise(...)` in that step, then `later("words")`.
What he does right behind an act of his is judged by what he sent, and not by what the session has confirmed: that comes later.
Each act of a person is one function, named by what he wants: its press, its key and its command all call that one.
Before you change words, look for each old one in all of the repository, by one search and not one for each: a check waits for it, `window.py` compares it with what a program of its kit printed, and a short word in quotes can also be a key of `state()` or an attribute, as `answers`, `marks` and `put by` were. Such a one stays, or what it is compared with changes in the same landing.
A command of your kit's `agent.py` does what the session must do. The widget sends the command and shows what comes back, by `@on("told")`. That hook runs with no key of his, so a `send` in it is refused and the view waits for good: what must follow the command, such as a new look at the changes after a commit, the verb of `agent.py` does before it returns.
A command of `window.py` hides the one of `agent.py` with the same name, and its signature gives the words that complete. So give it the same words, `def schedule(*what, every="", off="")`: with some it sends the line on, and with none it opens the view. With `line=""` nothing completed any more.
An agent gives a command of your window too, by `say("/changes", about="/")`, with no key of his. There `me.acting` is false, a `send` is refused, and its words land in his input: the view of the changes said "looks at what changed" for ever. So a command that asks the session for something shows then what stands already, and says which key looks. `xtask/check/doors.py NAME` plays it by each door. A question that it opens so takes no key of his before tab or a click, and what comes in does not move the place where he reads: a check presses tab before esc there, and ctrl+end before it seeks the newest row.

## What a frame costs

All widgets run again at each key, each move of the wheel, each second and each turn of a spinner, in a sandbox slower than your Python. All of them together have the time that `window-feel` gives to what follows the hand, in a session of some thousand calls.

- Compute from all calls only when one came or ended:

```python
key = len(calls), len(running())
if key != cache.key: cache.key, cache.rows = key, sorted(...)
```

- What many widgets ask in one frame, such as what runs, is worked out once in it: put `@once` on a function that takes no words. Multiply before you write a filter with `show()` in it: agents, times calls, times the kits that have a say. One list took 290 ms a frame, and 11 with `@once`. In a press or a key no frame stands, so each call works it out anew: ask it once before a loop and hand it on. The list of ctrl+p took 56 ms for each key so, and 5 after.
- **No frame reads the whole of a text that a call wrote, printed or gave.** What has ended changes no more, so put `@lasting` on a function of a call: it is worked out anew only when something came to that call. `short()` cuts before it reads. One widget took 27.8 ms a frame, and 1.9 once it was kept.
- The first draw of a thing counts too, for a turn of the wheel brings it: 1,290 million instructions where the bound is 200. Do not seek a line within a long text, `line in text`, but its words in a set of the words of that text, and only for the lines that show. A median over many turns hides such a one, so look at each turn alone.
- Draw only the rows that fit. Slice the list first, then make the nodes.
- `again(1 - me.now % 1)` draws at the next second, for seconds that show, and only while something runs. `spin()` of `widgets.py` asks for the next turn itself. A kit does not see the names of that file, so it writes one of its own from `again(0.12)`, as `kits/git/window.py` does. A widget that calls `again()` with nothing to show keeps a core busy all night. It holds for this step alone, since each step begins with none: in `@on` keep the hour in your state, and let the widget call `again()` until then.
- Work on a long text, such as a diff, once for each text, by `functools.lru_cache` or a dict under the name of its call.

## A wrap meets other kits

- `sorts("menu")["file"]` gives the newest def alone, while the menu of a person joins those of all kits: ask `brought["menu", "file"]`, or the entry of one kit hides all others.
- A wrap changes only what is asked by `show()`. `found()` and others are called by their name in the files of furb, so a `@wrap("found")` hid the list while enter still took a skill for `$HOME`, and the scenario held since no skill fitted its letters. Behind a sign of your kit whose words are for another program, `@widget("as typed")` gives true, as `kits/shortcuts/window.py`.
- `below` can be `None`, and another kit can have made it something else. Look at `below[0]` before you go into it, and give it back untouched when it is not what you know.
- The foot is a `row` of keys, and one `text` only while the pointer tells something. Its last cell is the free one, and who adds at the right takes that away: end a foot of your own with `text("")`, or its last key goes, such as `esc`. The foot shows its keys in order as long as they fit, so an offer that matters goes before `below`. What `@wrap("counts")` adds goes first of all: at 66 columns it is gone as soon as something runs, so a word about work stands in `top` there. What you add at its right is a `text(..., w=...)` of its own after a `text("", grow=True)`, since `right` of a cell in a row gets only what that cell has. Seek its words in the real window.
- To change a node inside, search it by its kind and its value, as the node `"e"` whose value is the draft, and never by its place: a new frame around the input hid the words of a kit that counted places.
- What you add to a row takes room from it. At 60 columns, leave it out.
- A fault shows as a line that names that of your file: read it in the images, since the window goes on.

## Its check

A kit holds what a person must be able to do in `WINDOWS` of its `check.py`: a name to the program of the model and a function that gets the window. `cargo xtask check window:<name>` plays it, and `window:<name>!` with its planted fault alone. Play both, since a scenario that is broken itself holds under `!`.
Play `cargo xtask check names` before the first scenario, 3 s. A kit sees the names of `window.py` alone, so a name of `widgets.py`, such as `draft` for `state("draft")`, raises. When an agent gives the command, the row that says so is gone after 8 s, and the scenario tells only of words that did not come: that cost six runs.
A new `@key`, also one that you split from another, gets a docstring or its words in `KEYS` of `kits/shortcuts/window.py`: `/keys` lists it as "It says nothing of itself" else, which three landings of one night did. `cargo xtask check window:all_keys` sees it.
`@key("*")` gets a key only when no function that names it took it, and one that returns nothing took it. So a new use of a named key goes into the function of that name, or that one returns False: `← →` for the effort stood in `"*"`, and `@key("right")` of `recall.py` took each right while left worked. Play each key of a pair, in each view that shows its hint: the scenario had pressed right in the palette alone.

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
A key, a press or a draft of the widgets of furb is proved in seconds with no window, session or build: a law in a file of its own in `xtask/check/hands/`, as `mends.py`, by `h.types()`, `h.key()`, `h.line()`, `h.draft` and `h.sent`. What a kit does for itself is `h.entry(kind, None, .., cause="created")`, and a window that has its past is `h.own["me"].whole = True`: with neither a law holds whatever the widgets do. Of the list of ctrl+p ask `rows()`, since `found()` has another order than the screen. Play one by `uv run -q --no-project -p 3.15 python -B xtask/check/hands.py NAME`.
Seek what only the wanted state draws, since a program shows its own lines while it is written and while it runs: what an agent said is found by `\n    words`, for in the program they stand behind a line number. `find()` takes the first row that fits, so `writer +\d` finds the message `/start_agent writer` with its hour before the row of the agent. In a wide window the list stands beside the room, and the top no longer says `2 agents`. `to main +script` in the input says that the window is ready. See the check fail once, with the act that it holds taken out.
