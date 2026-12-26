# Write a kit

A kit is a folder with a little Python that adds one power. It gives the agents verbs, people commands, and the window new parts. All of it goes when the kit is turned off. The core names no kit.

| File | What it is |
|---|---|
| `kit.toml` | `title`, `about`, `default` and its settings. Only this file must be there |
| `agent.py` | runs inside each agent, beside its programs |
| `look.py` | plain functions that run on the machine, outside of any agent |
| `window.py` | runs in each open window |

One of your own stands in `$FURB_HOME/kits/<name>`, for all projects. An open session takes it, and each change of it, by itself within seconds when `default = true`, and else by `/kits <name>`.

# The side of the agent

First read [`engine.py`](../crates/furb-agent/text/engine.py), all of it: each name there is a name of yours too, and so is each module that [`kernel.py`](../crates/furb-agent/interpreter/kernel.py) imports.

## A whole kit

`kits/watch/kit.toml`

```toml
title = "Watch"
about = "Runs a command again and again, and tells the agent when it says something else."
default = true

[settings.every]
title = "Seconds between two runs"
type = "seconds"
default = 60
about = "How long a watch waits before it runs its command again"
```

`kits/watch/agent.py`

```python
"""watch: runs a command again and again, and wakes you when it says something else."""
COMMANDS = {"watch": "Run a command again and again, and hear when it says something else"}
FIRST = ["watched()"]
vars(me).update({"watch": {}, "watches": 0} | vars(me))

def watch(command: str, every: int = 60):
  """Run a command each so many seconds, for a name such as watch1, which stop(), pause() and resume() take."""
  me.watches += 1
  name = f"watch{me.watches}"
  me.watch[name] = command, every
  start(_go, name)
  return name

def watched():
  """What you watch now."""
  return me.watch or None

async def _go(name):
  last = None
  while name in me.watch:
    command, every = me.watch[name]
    if not {"", name} & held:
      out = await bash(command, ok=None)
      if last not in (None, out): tell(name, f"{command} says now:\n{shorten(out, 2000)}", "reply")
      last = out
    await asyncio.sleep(every)

@on("begin")
def _again(*_):
  for name in me.watch: start(_go, name)

@on("call")
def _hear(kind, *words):
  if kind == "stop":
    for name in [*me.watch] if words[0] == "" else words: me.watch.pop(name, None)

_again()
```

`check/engine.py` plays this very text.

## What the agent reads of it

The docstring of the module, and the head and the docstring of each def and class that has one. No body, no comment, no setting. A def without a docstring works unshown, and one that begins with `_` is yours alone. What is shown stands in front of the past of every agent, so write what it gives and what one cannot guess from the name, as `engine.py` does. A kit has 1,000 tokens for it at most, and a good one takes 100.

## What `agent.py` may bind

| Name | What it does |
|---|---|
| a def | a verb of the agent and of every other kit |
| `COMMANDS = {"watch": "Run a command .."}` | these defs are commands of people too, with the words that they read. `/watch ls` runs `watch("ls")` as a program of that person, and he sees its value or what it prints. It can be an `async def` |
| `FIRST = ["watched()"]` | programs that run whenever the agent begins, before a model is asked: at its birth and after each compact. What they show stands in its past from there on, so show what is so now, and nothing when there is nothing |
| `BEFORE` | a def with no argument. The text that it gives stands in the question by which the kit compact lets the agent choose what stays. `""` asks nothing |
| a def with a name of `engine.py`, as `write` | takes its place for programs. `return below["write"](path, text)` goes on to the one before it, and `raise Refused(why)` forbids. A def `call(kind, *words, **k)` stands before all that begins, `bash()` and a reply too. A name of another kit is refused |

The words of a person fill the arguments in their order, and the last one takes all that is left: `/remind 20 Call Ann` is `remind(20, 'Call Ann')`. A number is a number unless the argument says `str`, yes and no are True and False, and `every=5` at the end goes by its name.

An argument with few values says them, `on: typing.Literal["on", "off"] = "on"`, and the window offers them. A type in quotes is a kind of thing that the window can complete: `"session"`, `"run"` for what runs, `"path"`, `"folder"`, `"model"`, `"kit"`, or one that your own `window.py` completes.

You get `settings`, the values of now, and `folder`, the place of your kit. When your text or a setting changes, `agent.py` runs anew from its top: its hooks, its tasks and what it bound before are gone by then.

## What you can do

| Do | For |
|---|---|
| `await bash(..)`, `read`, `write`, `ask` | as in a program. What a kit does wakes no agent, and its program does not see it |
| `await call("look", "watch", "sizes", ["src"])` | the JSON that `sizes("src")` in your `look.py` returns, within 10 seconds. It runs on the `python3` of the person, 3.9 or newer, with nothing installed. A def that gives such a call back can hand on `made=Text` and `show=show`, as `read()` does. There and in each `bash()` `$FURB_PROJECT` is a folder of the person for this project: a kit keeps there what belongs to the project and no commit should hold |
| `await call("furb", {"do": "begin", "name": "judge", "folder": "."})` | what a window can ask of furb, an agent can: `What` in [`furb-protocol`](../crates/furb-protocol/src/lib.rs) has each line, and `in` names another session |
| `await call("ask", "@people", "str", "Which door?", {"options": ["red", "blue"]})` | asks a person with a card of your own: your `window.py` has that dict as `q.form` |
| `tell("watch1", text)` | puts a text into the past under that name. With `"reply"` behind it, it wakes the agent |
| `await ask(str, "Repair it", me.name)` | gives the agent work that it owes you until it answers |
| `running["first watch"] = asyncio.current_task()` in an `@on("say")` | no model is asked until you `del` it in a `finally`: for what must stand there before the agent answers these words |
| `start(f, *words)` | a job of yours, beside all else. `asyncio.sleep()` in it wakes only you |
| `kits["web"]["page"]`, `"web" in kits` | another kit, if it is on |
| `loop.time()` | the time. The clock, chance and files of Python itself give nothing real |

`@on("say")` runs a def after each event of that kind, with its words. Each def that hears something ends its words with `*_`, since an event can get one more:

| Event | Words |
|---|---|
| `"begin"` | none that you need: the agent has begun, and all that crossed is there |
| `"say"` | `who, text`, and a type when it is an ask. A name with @ is a person |
| `"call"` | `kind, *words` of each call that a program makes, also `say`, `answer`, `stop`, `pause` and `resume` |
| `"done"` | `id, value, error` of each call that ended |

## Stop, pause and resume

A name that you give to a job, such as `watch1`, is one that people and agents use: `/pause watch1`, `stop("watch1")`. The engine keeps what is paused in `held`, with `""` for the agent itself, and says each of the three to you by `"call"`. So a job looks into `held` before each step, and a stop is yours to act on: with `""` it means all that works now. What only waits for its hour, as a reminder, ends by its own name alone.

## What stays after a compact

A compact, `/clear` and a new furb are one thing: the agent goes on in a new memory. `agent.py` runs there from its top, then comes what crossed, then `"begin"`.

- A plain value on `me`, as `me.watch = {}`, crosses. Read it from `me` each time. While your text runs from its top it holds nothing of before yet, so go on by `on("begin")`.
- A job ends, so begin it again, as `_again` above.
- A command or a question that is open goes on, and `calls["ask12"]` is it. Keep its name on `me` to await it again. Nobody else waits for it, so the agent reads its end.
- All else that your module holds is gone.

## Try it

```sh
uv run -q --no-project -p 3.14 python -B check/kit.py kits/watch 'watch("date", 5)' +60 '/watch("ls")' '@Is it on?'
```

It takes a second and no build. It runs the engine, your kit, its commands and its `look.py` for real in a new folder, and prints all that the agent reads. Each step is a program of the agent, `"forget()"` for a compact, `+60` for a minute that goes by, `/name(..)` for a command of a person, `@words` of his, or `=true` for his answer to a question.

Your `check.py` holds the laws of your kit. Each one is a play, with a fault that you plant in `agent.py` or `look.py`, as (old, new). `prove` plays it on the kit as it stands, where it must hold, and with its fault, where it must break:

```python
from kit import prove

def wakes(w):
  """A watch says what changed"""
  w.go("_ = watch('cat a.txt', 5)")
  w.go("await bash('echo one > a.txt')")
  assert "says now" in w.go("+10")

def goes_on(w):
  """It goes on after a compact"""
  w.go("_ = watch('cat a.txt', 5)")
  w.go("forget()")
  w.go("await bash('echo one > a.txt')")
  assert "says now" in w.go("+10")

prove("kits/watch", {wakes: ("last not in (None, out)", "not last"), goes_on: ('@on("begin")', "")})
```

`PYTHONPATH=check uv run -q --no-project -p 3.14 python -B kits/watch/check.py` runs it. `w.go(step)` gives what the agent reads of a step, `w.past()` all of its past, `w.said` what it said, `w.asked` what it asked of others, and `w.folder` is where it works. `prove(.., files={"a.txt": "one"})` lays files there first. `w.furb = f` answers the calls `furb` by a function of yours, as `kits/agents/check.py` does. A restart needs no law: the memory of an agent is kept as it stands.

# The side of the window

`window.py` runs in each open window, in a Python of its own with no files, no commands and no network. It draws from facts: what furb told of the sessions, and what the person opened, chose or typed. It runs anew from its top at each change of your kit, so hold nothing in it that must stay.

## A whole kit for a window

A folder `branch` with a `kit.toml` as above, and with `look.py`, which runs on the machine:

```python
"""branch: what git says of a folder."""
import subprocess

def branches(folder):
  got = subprocess.run(["git", "-C", folder, "for-each-ref", "refs/heads", "--sort=-committerdate", "--format=%(HEAD)\t%(refname:short)\t%(subject)"], capture_output=True, text=True)
  return [line.split("\t", 2) for line in got.stdout.splitlines()]
```

And with `window.py`:

```python
"""branch: the branch of the folder, and a way to another one."""

def known():
  """Each branch as [a star for the one in use, its name, its last title]."""
  return look("branch", "branches", view.talk.state.get("cwd", me.folder)) or []

@draws("top")
def top(below):
  used = next((name for star, name, _ in known() if star == "*"), "")
  return row(column(below(), grow=True), text(("  " + used, "dim"), w=len(used) + 2, on="branch")) if used else below()

class Branches(Sheet):
  empty = "This folder has no branch"
  def rows(self):
    return [item(name, name, (said, "dim"), [("enter", "go there", lambda name=name: goes(name)), ("c", "copy its name", lambda name=name: copy(name))]) for _, name, said in known()]

def goes(name):
  keys.on = ""
  run("await bash({line}, show=span())", line=("git", "switch", name))

@command
def branches(name: "branch" = ""):
  """Show each branch of this folder, or go to one."""
  goes(name) if name else show_view("Branches")

completes("branch")(lambda word: [[name, said] for _, name, said in known()])
press("branch", tip="click to see each branch")(lambda _: show_view("Branches"))
key("f6")(lambda: show_view("Branches"))
```

That is a word at the top, a list, `/branches other`, a completion behind `/branches `, a press and a key. Turned off, all of it is gone.

## The doors

| Door | What the function below it does |
|---|---|
| `@draws("top")` | `f(below, *x)` gives what stands in that part, and `below()` is what stands there without you. The parts are below |
| `class Mine(Sheet)` | a list in the place of the talk: `rows()` gives each `item()`. Arrows, a search by typing and esc are there already. `show_view("Mine")` opens it. `item(name, left, right, does, below=.., find=..)` has rows that show while he stands on it, and more words by which he finds it. `self.asks("New name?", then, text=name)` asks a text there, `those=[(value, words)]` one of some, `hidden=True` a key |
| `class Mine(Page)` | one long thing that scrolls: `body()` gives its widgets from the top |
| `class Mine(View)` | rows over the input that stand as long as `stands()` says so. `draw()` gives them, `keys()` its keys while it has them, by `keys.on = "Mine"` |
| `@command` | `def name(words)` is `/name`, and its docstring the line in the list. `"path"`, `"folder"`, `"session"`, `"run"`, `"model"`, `"kit"` or a kind of your own as the type completes a word |
| `@completes("branch")` | `f(word)` gives what a word of that kind can be, each as `[name, what it is]` |
| `@press("branch", tip="..")` | `f(rest)` does what a press does on each thing whose `on=` is `branch` and maybe more words. `tip` stands in the foot under the pointer |
| `@menu("session")` | `f(rest)` gives what the right button offers there, each as `[words, function]` |
| `@key("f6")` | a key that nothing else takes at that moment. `/help` shows its docstring |
| `@on("row")` | `f(talk, row)` hears each row of a session. Also `"view"` when he goes to another session, `"says"` with his words, where True takes them from the agent, and each kind of `Told` in [`furb-protocol`](../crates/furb-protocol/src/lib.rs), as `"notes"` or `"state"` |

A function that raises shows as one line with its place in your file, and what stood below it stands in. A press and a key do the same thing by one function, and each thing has both.

## The parts

| Part, with its words | It is |
|---|---|
| `top`, `foot`, `input`, `welcome` | the first row, the last row, his draft, and the page of a session with no word yet |
| `work, wide` | rows of the side below the sessions, for what goes on, as a list of tasks. With nothing to tell give `below()` |
| `session, s, wide` | the pieces behind the name of a session in each list |
| `context, wide` | rows in `/context` under the bar |
| `model` | the pieces behind the name of the model under his input: `[*below(), ("  plan", "accent", "plan")]` |
| `question, q, n` | the card of a question that waits. What your agent gave as `form` is in `q.form`. Its parts are `asked, q`, the text, and `choices, q`, the answers |
| `questions` | the questions to him, in their order: the first is on the card, and one that you leave out waits elsewhere |
| `gave search, b` | what came of a call of your kind `search`, at the right end of its row: `("3 found", "dim")`, or several such pieces |
| `call search, b` | all that such a call gave, once he opens it |
| `accounts, wide` | rows of the side above its bar, for what is left of something |
| `skills` | what `$` offers, each as `[name, what it is]` |
| `fence chart, text, wide` | a fence of that name in any Markdown |
| `inks, dark` | the colors, a dict by name: change some of `below()` |

## What a widget is made of

`text("plain", ("bold one", "bold"), ("press me", "accent", "branch"))` is a row of pieces: words, look, and what a press on it does. `text(.., lead=, right=, cut=True, fill="mark", on="branch")` has a sign before it, something at its right end, one line only, a paper, and a press for the whole row. `column(..)` puts widgets below each other and `row(..)` beside each other, where `w=20` is a width and `grow=True` takes the rest. `markdown(text)`, `code(text, "rust")`, `table(rows)`, `plate(x)` for a paper of its own, `icon("done")`, `seconds(75)`, `clock(at)`, `many(3, "file")` and `short(text, 60)` do the rest.

A look is one or more of these words: `bold`, `dim`, `faint`, `accent`, `good`, `bad`, `warn`, `you`, `link`, `keyword`, `number`, `string`, `call`. Give no color of your own, so it can be read on each paper. Never build a text wider than its `wide`: a phone has 70 columns.

## What you know and what you can do

| Name | It is |
|---|---|
| `view.talk` | the session that he sees: `.name`, `.state` as `State` of the protocol, `.acts` by name, and `.log`, all that was said and each program in its order. An act has `kind`, `words`, `code`, `value`, `error`, `at`, `end` |
| `stands` | each session by its id, as `Stands` |
| `me` | `who` he is, `now`, `width`, `height`, `folder`, `notes`, `kits` |
| `settings` | the values of your kit |
| `look("branch", "branches", folder)` | what that function in your `look.py` gives, asked anew each 10 seconds while it shows. `None` before the first answer |
| `given("paths", word="src")` | the same for each line of the protocol that reads |
| `run("stop({name})", name=x)` | a program in the session in his name, only from a key or a press. Each value stands there as Python writes it, and a tuple as a command line with each word quoted. Never build a program from a text yourself: the name of a branch or of a file can hold code |
| `send("begin", "", folder=.., name=..)` | each other line. What your kit keeps for him: `send("note", name="branch.pins", value=[..])`, which every window then has in `me.notes` |
| `Program("hear.py", heard, "word")` | a program of your kit where he sits, for what only that machine has, as a microphone. Each side writes one JSON to a line: `.say(at=1)`, `.end()`, and `heard(line)`, with `None` at its end and the reason in `.why` |
| `state("mine", open=False)` | an object that stays with the view of this session, also after a restart |
| `notice("copied")`, `copy(text)`, `again(1)` | a line for some seconds, his clipboard, and one more frame in a second |

What an agent does belongs into `agent.py`, and both sides meet in a file, a note or a command.

## See it

```sh
uv run -q --no-project -p 3.14 --with pyte --with pillow python -B check/look.py kits/branch 'open 120x24' 'wait 1' look 'type /branches' 'key enter' 'wait 1' 'png /tmp/a.png'
```

It opens the real window on the real furb with your kit on, does each step of [`check/play.py`](../check/play.py), and prints the screen at each `look` and at the end. `png` draws it as a person sees it: look at that image before you call a view good, and at `open 70x28` too.
