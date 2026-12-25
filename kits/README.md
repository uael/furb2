# Write a kit

A kit is a folder with a little Python that adds one power. It gives the agents verbs, people commands, and the window new parts. All of it goes when the kit is turned off. The core names no kit.

| File | What it is |
|---|---|
| `kit.toml` | `title`, `about`, `default` and its settings. Only this file must be there |
| `agent.py` | runs inside each agent, beside its programs |
| `look.py` | plain functions that run on the machine, outside of any agent |
| `window.py` | runs in each open window |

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

The docstring of the module, and the head and the docstring of each def and class that has one. Nothing else: no body, no comment, no setting. So a def without a docstring works and is not shown, and one that begins with `_` is yours alone. All that is shown stands in front of the past of every agent, so write it as `engine.py` is written: what it gives, and what one cannot guess from the name. A kit has 1,000 tokens for it at most, and a good one takes 100.

## What `agent.py` may bind

| Name | What it does |
|---|---|
| a def | a verb of the agent and of every other kit |
| `COMMANDS = {"watch": "Run a command .."}` | these defs are commands of people too, with the words that they read. `/watch ls` runs `watch("ls")` as a program of that person, and he sees its value or what it prints. It can be an `async def` |
| `FIRST = ["watched()"]` | programs that run whenever the agent begins, before a model is asked: at its birth and after each compact. What they show stands in its past from there on, so show what is so now, and nothing when there is nothing |
| `BEFORE` | a def with no argument. The text that it gives stands in the question by which the kit compact lets the agent choose what stays. `""` asks nothing |
| a def with a name of `engine.py`, as `write` | takes its place for programs. `import furb` and `furb.write(..)` is the first one, and `raise Refused(why)` forbids |

The words of a person fill the arguments in their order, and the last one takes all that is left: `/remind 20 Call Ann` is `remind(20, 'Call Ann')`. A number is a number unless the argument says `str`, yes and no are True and False, and `every=5` at the end goes by its name.

An argument with few values says them, `on: typing.Literal["on", "off"] = "on"`, and the window offers them. A type in quotes is a kind of thing that the window can complete: `"session"`, `"run"` for what runs, `"path"`, `"folder"`, `"model"`, `"kit"`, or one that your own `window.py` completes.

You get `settings`, the values of now, and `folder`, the place of your kit. When your text or a setting changes, `agent.py` runs anew from its top: its hooks and its tasks from before are gone by then, and what it bound too.

## What you can do

| Do | For |
|---|---|
| `await bash(..)`, `read`, `write`, `ask` | as in a program. What a kit does wakes no agent, and its program does not see it |
| `await call("look", "watch", "sizes", ["src"])` | the JSON that `sizes("src")` in your `look.py` returns, within 10 seconds. It runs on the `python3` of the person, 3.9 or newer, with nothing installed. A def that gives such a call back can hand on `made=Text` and `show=show`, as `read()` does |
| `await call("furb", {"do": "begin", "name": "judge", "folder": "."})` | what a window can ask of furb, an agent can: `What` in [`furb-protocol`](../crates/furb-protocol/src/lib.rs) has each line, and `in` names another session |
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
