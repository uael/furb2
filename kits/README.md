# Write a kit

A kit is a folder with a little Python. It gives the agents a function, you a command, and the window a new part. It works in every open session a second after you save it.

The quickest way is to ask: "Make a kit that lists what the code still has to do." By hand it goes so.

## A command and a function

Two files in `~/.furb/kits/todo/`. A kit in `.furb/kits/todo/` of a project belongs to that project alone.

`kit.toml`

```toml
about = "Lists what the code still has to do."
default = true
```

`agent.py`

```python
"""todo: `await todo("src")` lists what the code still has to do."""
COMMANDS = {"todo": "See what the code still has to do"}

async def todo(folder: str = ".") -> str:
  """Each TODO below a folder, with its place."""
  return await bash(f"git grep -n TODO -- {folder}")
```

Now `/todo src` works in the window, `furb say "/todo src"` in a shell, and `await todo("src")` in each program that a model writes. The model knows it by the first line and the line below `def` alone.

## A part of the window

`window.py` beside them:

```python
@wrap("top")
def hour(top):
  """The time, below the first row."""
  again(30)
  return column(top, text((clock(me.now), "dim")))
```

A fault in it shows as one line, and your window goes on without it.

## A theme

One file adds a theme to the list of `/theme`, `~/.furb/kits/sunset/kit.toml`:

```toml
title = "Sunset"
about = "Adds the theme Sunset."
default = true

[settings.theme]
title = "Sunset"
about = "a warm evening at the sea"
type = "list of texts"
default = ["ink=#f3e9dc/#2b2118", "accent=#ff9e64/#a8480f", "you=#7fb4ca/#1f5f7a", "good=#98bb6c/#4a6b1f", "bad=#ff7b72/#b3262e", "warn=#e6c384/#7d5a00"]
```

The first color is for dark paper, the second one for light paper. The names are ink, accent, you, good, bad, warn, keyword, string, number, call, rose and link. Any other comes from these or from furb. With no kit, `[[kits.theme.themes]]` in your `furb.toml` takes a `name` and `colors`.

To bring a kit from git: `/install owner/repo`, and `/upgrade` for its newest version. Examples: [`kits/ceiling`](ceiling/agent.py) stops an agent at a budget, and [`kits/git`](git/agent.py) has a view.

# All doors

How to use them well stands in the skills [`kits`](../.agents/skills/kits/SKILL.md) and [`window-widget`](../.agents/skills/window-widget/SKILL.md).

## The folder

| File | What it is |
|---|---|
| `kit.toml` | its name, settings and models. Only this file must be there |
| `agent.py` | runs inside each agent: verbs, commands and hooks. A model reads it down to the line that begins `# What follows is in no text` |
| `window.py` | runs in each open window |
| `look.py` | what the window asks of the machine of the session: it reads `said` as JSON and prints JSON. Its first line names what runs it, else `python3` |
| `skills/NAME/SKILL.md` | a text for the work that needs it. `metadata: {furb: code.py}` in its head runs that file with it |
| any other program | started by `bash()` from `settings["folder"]`, by `Program()` in the window, or as `[provider]` |

Of two kits with one name the first of these places wins: the session, `.furb/kits` of the project, `~/.furb/kits`, furb itself. What a project brings waits for `/config trust` of a person, and a program beside the window that an agent made waits until he turns that kit on.

`kit.toml` takes these:

| Key | What it says |
|---|---|
| `title`, `about` | what a person reads in the list of kits |
| `default` | whether it is on for all. `/config kits.NAME.on` turns it on and off |
| `[settings.KEY]` | a setting: `type`, `default`, `about`, `title`, `words` that a person reads and types in place of a value, `least` for a number below 0. Types: yes or no, text, model, number, percent, seconds, secret, words with `or` between them, and list of texts, models, numbers or tables, these with `[settings.KEY.fields]` |
| `[provider]` | `program` asks the models that match `models`, such as `["desk/*"]`. `names` is the setting whose tables name more of them, `efforts` maps a pattern to its levels, `who = true` lets the program say whose account answers, and `first = true` which model the person used elsewhere |

## The doors of an agent

`agent.py` has each name that a program of a model has, such as `bash`, `read`, `write`, `ask`, `say`, `config` and `asks`, and these:

| Door | What it does |
|---|---|
| a public `def` or `async def` | a verb of each agent and a command of people, as `/todo src` or `/todo folder=src`. `_name` is yours alone |
| `COMMANDS = {"todo": "What it does"}` | what a person reads of it. `""` leaves it to agents, and `"/new"` leads there from an older name |
| `WORDS = {"todo": {"folder": "folder"}}` | what fits an argument: a kind that a window completes, a list, or `""` for any words |
| `settings` | the values of now, with `settings["folder"]` for the place of the kit |
| `vars(me).setdefault("todo", {})` | your state. It outlives off and on, and a copy of the agent takes it along |
| `call(kind, *words, made=, show=, before_reply=)` | begins something outside. `made` turns the raw value into the result, `show` picks what the model reads, and `before_reply=True` holds the next reply until it ends |
| `talk(name, **line)` | says a line to another agent, as each client does |
| `call("trusts", {name: text})` | whether code that you found in the folder may run: `""`, or why not |
| `call("back", ...)`, `call("cost")`, `call("model", name)`, `reload()` | go back to an earlier row, what was spent, another model, all kits anew |
| `to_inbox(who, text)` | the next turn holds it. It wakes nobody |
| `stand(name, text)` | a text that stays, also after a compaction, until `""`. Only its changes are told again |
| `hearer(a.by).unread = True` | wakes who began the call `a`. `asks["room"].unread = True` wakes the agent |
| `raise Refused(why)` | ends the call with words for who made it |
| `ask("@people", ...)` | asks people. `call("ask", "@people", "None", words, [{"state": "NAME", "goes": True}])` with `by` set to `None` tells each window how the agent stands |
| `kits["other"].verb`, `await kit("other")` | another kit, at the moment of use. `"other" in kits` says whether it is on |
| `loop().time()`, `asyncio.sleep()`, `loop().call_later()` | the clock. Files, chance and the network come by calls alone |

`@on("message")` runs a function after that event:

| Event with its words | When |
|---|---|
| `created(name, model, given, at)` | the agent begins, fresh or as a copy |
| `message(who, to, about, text)` | somebody speaks. A name with `@` is a person |
| `ask(id, answer_type, text, first_programs, who)` | it is asked |
| `call(kind, *words)`, `done(id, value, error)` | a call begins, and one ended, also a question by its answer |
| `say(to, about, text)` | the agent speaks |
| `stop(id, who)` | something was stopped, `who` when a person did |
| `command(who, line)` | a person typed a command, which has begun |
| `rest()` | the last thing that ran for an ask ended |
| `tick()` | a time came for which something waits |
| `kit(name, code, settings)` | a kit came, changed or went, then with no code |
| `set(key, value, was, file, line)` | a setting has another value |
| `compact()` | before a compaction: give work to wait for, or a question for the model |
| `forget()` | a part of the past went |
| `back(to, model, stands, given)`, `undone(why, program)` | the agent went back, and a step was cut and undone |
| `named(name, who)` | the agent has another name |
| `unsaid(row, who, text)` | a person took words back |
| `untaken(path, why)` | a text of furb or of a kit does not run |

## The doors of the window

`window.py` has each public name of `furb://crates/furb-window/widgets/window.py`, and none of the files beside it.

| Door | What it does |
|---|---|
| `@widget("clock")` | `show("clock")` gives what this function gives. The same name replaces it |
| `@widget("picture")` | draws `![name](path)` of a message, from path, name and columns. `None` leaves it |
| `@widget("opens")` | whether the kit takes a press on a link or a file, by its words, such as `src/a.rs:12`. What none takes goes to its own program |
| `show("heights", nodes, wide)`, `show("part of", node, wide, lo, hi)` | the rows that each of these takes, and one with its rows `lo` to `hi` alone, for a long text |
| `@widget("fence chart")` | draws each fence with that word, from its text and columns, and `"fence rows"` each table. `None` leaves it |
| `@wrap("top")` | gets what stands there, or `None`, and gives what stands there now. `hide("top")` empties it |
| `@command` | a command in this window. Its first line is its help |
| `known_as("todo", "tasks")` | other words by which he finds a command |
| `@key("ctrl+g")` | runs at a key. `False` passes the key on, and with `over=True` it comes before what has the keys |
| `@click("bed")`, `@tip("bed")`, `@menu("bed")`, `@wheel("bed")` | the press, the resting pointer, the second button and the wheel on what has `on="bed 3"`. They get `"3"`, the wheel its rows too. A tip gives text, a menu `[label, function]` pairs |
| `@complete("#")` | what a sign, `"/name"` or a kind of `WORDS` completes: from the word so far to `[name, about]` pairs |
| `@on("line")` | hears an event, see below |
| `class Jobs(View)` | a view over the page: `room()` draws it, `keys()` gives each key as `(key, word, what it does)`, `move(by)` hears the arrows and the wheel. `foot()`, `input()` and `end()` can be your own. `Jobs.open()` puts it up, `Jobs.shown()` gives it or `None` |
| `await choose(title, options)`, `sure(title)`, `ask(title, text, lines=True)` | a question to this person, `None` after esc |
| `state("todo", open=False)` | your state, kept through a new version and a restart, once an attribute gets another value |
| `send(say=, to=)`, `send(command=)`, `send(stop=)`, `send(answer=, value=)` | speaks for the person, in the step of his key or press alone. `promise(to=)` at a key gives the right to do so once within 10 seconds |
| `look(kit="todo", said={})`, `look(files=[])`, `look(paths="word")` | asks the machine of the session: it gives what was last seen, and draws again at the answer |
| `Program("ear.py", heard, *words)` | runs a file of the kit where he sits. `heard` gets its lines of JSON, and `None` at its end. `.say(**line)` and `.end()` |
| `opens(agent)` | the words of a command that opens one more window on this session |
| `notice(text, style)`, `copy(text)`, `again(seconds)` | a line that goes by itself, the clipboard, a frame after that time |

These parts take a `@wrap`, and never a `@widget`, which takes the wraps of other kits away. In brackets stands what it gets beside:

| Where | Parts |
|---|---|
| the page | `top`, `room`, `list`, `input`, `foot`, `notices`, `questions`, `requests`, `runs`, `welcome`, `screen`, `dialog` |
| the side | `side`, `work` (wide, most), `changed` (wide, most), `near` (wide, most), `context` (wide), `accounts` (wide), which gives rows `(name, note, span, share, press)` |
| one thing in the room | `talk` (item), `program` (item), `ask` (item), `call` and `call KIND` (call, named, whole), `inner` (call, whole), `card` (agent, how), `gave` (agent) |
| small words | `counts` in the foot, `steers` (agent, person) beside the model, which gives pieces, `offers` for a draft, `asleep`, what is off and found behind `/`, as `{name: (about, word, does)}`, `logins`, `mends` (model), `undoes` (agent, names) |
| what is no row | `rows` (drawn), what the room shows of a view as `[key, node]`, the oldest first. `deeds`, the list of ctrl+p, made of `deed(name, does, ...)`. `says` (line), what he sends as it leaves, such as `{"say": words, "to": agent}`, given back with more. `hides` (call), whether a call is housekeeping. `inks` (dark), the color of a text and the hues from which all looks are made for the paper. `theme`, the looks |

Events for `@on`: `line` (each line of the session), `told` (line, text) for what came of a command of his, `ran`, `kept` and `refused` for what became of what he sent, `drawn`, `shows` and `grown` for the view, `linked`, `lost`, `focused`, `size`, `pressed` (name), and `key`, `type`, `paste`, `click`, `release`, `wheel` and `caret` for his hands.

What it knows: `calls[agent, name]` with `kind`, `words`, `at`, `end`, `value`, `error` and `lasted`, `live[agent, name].text` for what a call wrote so far, `agents`, `items`, `running()`, `questions()`, `living()`, `posture(words)`. `me` has `now`, `width`, `height`, `who`, `may`, `people`, `folder`, `home`, `first`, `linked`, `focused`, `tip`, `beside` for a side that shows, `opened` for the agent that this window was opened on, `releases` for a terminal that tells when a key goes up, and `config["keys"]` with each setting. Put `@once` on what many ask in one frame, and `@lasting` on a function of a call.

A widget gives one of these:

| Node | What it is |
|---|---|
| `text(*pieces, ...)` | a paragraph. A piece is a text, `(text, style)` or `(text, style, on)`. `[text, style]` shows code as it is, where the others write `~` for the home |
| `column(*x)`, `row(*x)`, `middle(x)` | one below the other, side by side, in the center. In a row `w=20` is a width and `grow=True` takes the rest |
| `box(x, title=)`, `plate(x, fill)`, `paged(x)`, `above(x, y, node)` | a frame, a card, the sides of the page, over all else |
| `markdown(said)`, `python(code)`, `code(text, lang)`, `table(rows)`, `picture(path)` | what is said, code and an image, drawn |
| `feed(items, skip=)`, `hints(*those)` | named widgets of which the end shows, and the keys of a foot |
| `icon("done")` | a sign of `ICONS`, which each client draws its own way. A kit adds more |
| `edit(value, caret, hint=, most=)` | a field. Its `lead` is `pieces(...)` |

| Option of `text` | What it does |
|---|---|
| `lead`, `right`, `rest` | stand before the first row, at its end, and fill what is free between |
| `cut=True`, `char=True` | one row with `…`, or a wrap at any sign |
| `most=4`, `tail=True`, `measure=72` | so many rows, the last ones of them, and a wrap at that column |
| `fill`, `on` | the ground of the row, and its name for a press |

Styles: `accent`, `you`, `good`, `bad`, `warn`, `dim`, `faint`, `line`, `link`, `keyword`, `string`, `number`, `call`, and `bold` beside any. Grounds: `fill`, `quiet`, `mark`, `pick`, `float`. `on="link ADDRESS"`, `on="file PATH"`, `on="key enter"` and `on="open AGENT CALL"` act by themselves.
