---
name: kits
description: Use before you write or change a kit of furb (a folder in kits/ with a verb, a hook, a setting, a command, a part of the window or a program), and before you add to the core what only one feature needs.
---

# Kits

A kit gives furb one power, and furb is whole without it. This folder holds a small one that runs, `green`: it keeps a command true while the agent works. Read `green/agent.py` and `green/check.py` whole now. Each rule below names the part of it that follows the rule.

See it run before you write yours. This needs no build, no daemon and no model, and takes seconds:

```sh
KIT="uv run -q --no-project -p 3.15 python -B xtask/check/kit.py"
$KIT .agents/skills/kits/green                      # its scenes, its planted faults, then random orders of events
$KIT NAME --only "WORDS OF A SCENE"                 # one scene of kits/NAME, while you write it
$KIT .agents/skills/kits/green --play "say(await green('make'))" hold "say('done'); await write('a', 'x')" "end true" "fail it broke"   # all that the agent reads, step by step
```

`--play` is the way to look at a kit as a model meets it. Play yours after each change, and read each line as an agent that knows nothing else.

## 1. Is it a kit?

Ask: does furb still work without it? Then it is a kit, however useful it is. The core names no kit, and `xtask/check/apart.py` breaks when it does.
When your kit needs something that the core does not give, look for the hook, the call or the `made` that gives it already. When there is none, add the general form to the core, one that a second kit would use in the same words, and never a door for yours.
Look at what stands in `kits/` first. A verb more on a kit that has the subject is better than a second kit about it.

## 2. The files

`cargo xtask new kit NAME` writes the first three. With no build, begin from a copy of `green`. A name has small letters and `_`, and is no word that `crates/furb-agent/text`, `xtask/check/orders.py` or a string of the core holds already, also without its last `s`, or `apart` is red there: `why` had 131 hits, and `git grep -i` names them in a second.

| File | What it is |
|---|---|
| `kit.toml` | `about`, one line that a person reads in the list of kits. `default`, whether it is on for all. `[settings.x]` with `type`, `default`, `about`, `title`, one to seven plain words that the window shows in place of the key, `words`, what a person reads and may type for a value that says nothing by itself, such as `{ "0" = "never", "*" = "* minutes" }` with `*` for each other value, and `least` for a number that may be below 0. A `title` at the head names the kit itself |
| `agent.py` | the verbs and the hooks. It runs inside each agent |
| `check.py` | scenes and planted faults, with no model. A kit with a `window.py` and no `agent.py` has only `WINDOWS` there: `xtask/check/window.py NAME` plays them, and `kit.py` knows no such kit |
| `window.py` | a part of the window. Load the skill `window-widget` before you write one, for its code, and `window` for how it looks |
| `look.py` | what the window asks of the machine by `look(kit="NAME", said={...})`: a program that gets `said` as JSON on stdin, prints JSON, and changes nothing of the person. The session runs it, so it works for a guest too. `kits/git/look.py` is one. Its first line says what runs it, and with none python3 does: neither it nor the program of a model needs a `chmod` |
| `try.py` | the real program of the kit against a stand-in server |
| `skills/NAME/SKILL.md` | what an agent needs only once it does the work of the kit |
| `AGENTS.md` | what only who changes the kit needs: its decisions with their weights, and its traps |

`default = true` costs each agent the text of your verbs in each request, so it is for what most work uses. A kit that needs an account, a server or a habit starts with `false`.
A setting is for what two people want differently. What one right value answers is a constant.

## 3. The verb and its docstring

The agent reads the top of `agent.py`, down to the line that begins `# What follows is in no text that you read at your start.` That text is all the teaching that your verb gets. A kit that comes later in a session is taught by the signature and the docstring alone, so nothing that the agent needs stands in a comment beside them.

```python
# bad: it says what the code does, and no agent knows when to call it
async def green(command: str, keep=True) -> str:
  """Runs the command, registers it in the kept commands and returns a status string."""

# good: what it gives, the moment, what comes back later, and what the agent then need not do
async def green(command: str, keep=True) -> str:
  """Keep a command true, such as the tests of what you change: it must hold now, runs again after each write(), and wakes you when it breaks. So go on with your work and do not run it yourself. keep=False lets it go."""
```

- One verb does one thing that the agent wants. Turn off by an argument of the same verb, or by `stop(name)` when what runs is a call, and not by a second verb.
- Each verb is a command of a person too: `/green cargo test`. The types come from the annotation, else from the default, so give each argument one of them. An argument named `id`, `to`, `name`, `key` or `label` takes one word, and the text after it goes to the next one. A yes or no behind it takes nothing so: `/later ask12 no` asked for one named `ask12 no`, so a window sends `/later on=no ask12`.
- Whom a function is for stands in `COMMANDS` of `agent.py`, `{"green": "Keep a command true"}`: a few words put it into the list of people, `""` leaves it to agents. A second sentence there says to them what it does, `"Keep a command true. It runs after each change"`, since the docstring is for a model. What its words name stands beside it, `WORDS = {"green": {"command": ""}}`: a kind such as `"agent"` or `"open wish"`, a list of the few values, or `""` for what he writes himself. The window then offers what fits, and a `window.py` brings a kind of its own by `@complete("job")`, a function that gives rows of a name and a few words. `cargo xtask check commands` fails on a listed word that says nothing.
- A name says what the verb does to a person who read no guide, as `drop_wish` and `pr_threads`, since names of all kits stand in one list and one program: `drop` or `account` says neither of what nor whose. When you change a name, `"old": "/new"` in `COMMANDS` still leads who types the old one. Look for the old word alone in quotes too: a line that is put together, as `"/" + what`, holds no `/old` for a search, and a pause then ended by a name that was gone.
- Each name with no `_` in front that is no module goes to the agent, as a verb that it did not ask for. So `from asyncio import Event as _Event`, and `def _runs(...)`.
- What a verb returns is told to the person who typed it, so a `say()` of the same words beside it tells him twice. Say it only when a hook ends the thing by itself.
- An agent seldom prints what a verb returned, and then never reads it. What it needs at a later step, such as the call that comes next, goes by `to_inbox`: a small model made a kit, never saw how to hand it on, and asked the person instead.
- What cannot be done raises `Refused` with the call that works, and with the real names in it: `` `cargo tset` is not kept. Kept true, …: `cargo test` holds ``. An answer such as `False` or "nothing found" is read as done.
- What the text says must be true at each moment. `green` awaits the first run before it says "holds".

The words themselves are a craft of their own: the skill `model-text`.

## 4. State

```python
_kept = {}                                   # bad: empty after off and on, and a copy of the agent starts with none
_kept = vars(me).setdefault("green", {})     # good: `me` outlives the kit, and a copy takes it along
```

Keep there what is true of the agent, in plain values. What stands in the calls, the asks or the history is read from there each time: a note beside them says something else after a copy or a compaction.
Read a setting where you use it. New settings replace `settings` and run nothing again, so `_BOUND = 60 * settings["minutes"]` at the top keeps the old value for ever.

## 5. Calls: all that is outside

A file, a command, the clock, the network and chance are met through a call only: `read`, `write`, `bash`, or your own `call(kind, ..., made=...)`. So the daemon does it, a stop reaches it, and a scene can end it in any order. `open()`, `time.time()` and `random` in `agent.py` do none of that. The time is `loop().time()`, and a timer is `await asyncio.sleep(seconds)` in a program or a hook, as in `kits/patience`. A wait that must hold an ask open is a call: an ask for which nothing runs is asked again at once.

- `made` turns the raw value into what the agent gets. A raise in it reaches the one who awaits, so check the value there.
- `show` is what the turn says of the call. `before_reply=True` holds the next request to the model until it ends: only for what the model must have read before it goes on.
- What a person sends can name a thing that is still being made, as a picture that gets small: give it its name at his key, since the window lets no other words go later, and let a hook on `message` and `ask` hold the reply until it stands there, by `a = bash(...); a.before_reply = True`. The wait has an end of its own and reads why nothing came, as `_comes` in `kits/sight`. To hold his message or his `enter` instead costs him the order of his words, or the words.
- Do not follow a call with `add_done_callback`: it counts as a program that awaits it. Wrap `made`, or await it in a hook. What waits for an end reads each name as it stands then: bind it, as `def made(got, path=path)`, when a loop below gives it another value. One in `kits/memory` noted a change for another file, and each agent got that file whole again.
- What a verb starts and nobody awaits is told at its end and wakes the model. What a hook starts and nobody awaits is told only when it fails, under a name that says nothing. So await each call where you know what its end means, as `_again` does.
- An agent that begins hears `created`, then `set` for each value that differs from its default, all in half a second. So a look that begins at both finds the call of the first one in `calls` and awaits that, as `_told_by` in `kits/skills` does.
- A timer that nobody cancels keeps a program alive that nothing can wake any more. Cancel it when what it waits for ended (`kits/patience`).

## 6. Hooks

`@on("done")` and its like run your function at a moment. A call that a hook makes belongs to no ask, so its `by` is `None`. A fault in it goes to the inbox under the name of the function and stops nothing: the agent reads it, so a hook that fails at each event fills its context.

Ask three things at each hook:
1. **Whose event is it?** `names` holds the calls of the agent alone and `calls` those of all. `_wrote` looks in `names`, else each file that a kit writes for itself would run the tests.
2. **Who must know?** `to_inbox(name, text)` tells with the next request and wakes nobody. `p.unread = True` on the ask wakes it. Each wake is a paid request, so wake only for what changes the next step: `green` wakes when a command breaks, and says that it holds again without waking.
3. **Is it a person?** What a person starts by a command is his to the end, and no model may be paid for it, so wake by `hearer(call.by).unread = True`, which is he himself then. Only where to wake the agent is what he asks for, as with a reminder, wake `asks["room"]`.

## 7. What a kit lives through

| What happens | What it does to a kit | In `green` |
|---|---|---|
| Two at once | two events come before the first call ended, and the older answer comes last | `_wrote` stops the runs from before this write |
| Off | hooks, verbs, programs and calls go. `me` stays | nothing to do |
| On again | `agent.py` runs again, over the state that is there | the last line tells what is still kept |
| A copy of the agent | state comes along. Calls, asks and the inbox are empty, programs are let go | what is kept runs again after the next write |
| A compaction | turns go, and with them all that you told, but not a text that you gave by `stand(name, text)`. The event is `forget` | `_tells` looks whether a turn still holds it, and tells it again |
| A stop | the ask and its calls end by `CancelledError` | `_again` catches `Refused` alone |
| A step that was undone | what a kit runs can be let go with it, a timer too | `_wrote` begins anew at the next event |
| Another setting | `settings` changes and nothing runs | `_runs` reads it at each run |

Judge what a compaction left by the turns: `any(t[1] == now for t in history + inbox)`. A flag such as `told = True` in `me` outlives the text that it speaks of, and the agent then loses its list in silence.
Never catch `BaseException` or a bare `except`: it eats the stop.

## 8. Another kit

Reach it at the moment of use, and do without it when it is off:

```python
if "threads" in kits: kits["threads"].thread(...)
```

A name taken from it at the top is one of a kit that may be off by now, or was off when yours began. When a verb of yours is nothing without the other, begin it by `await kit("threads")`, which gives it to this agent or raises why not. The event `kit` says that one came or went.

## 9. A program of the kit

What `agent.py` cannot do, such as to open a connection, stands in a program beside it, which a verb starts by `bash` from `settings['folder']`, as `kits/web` does. It runs on the Python of the machine, which can be 3.9, with nothing installed: use the standard library, and no newer syntax. It says why it failed on stderr in words that the agent can act on, and exits with 1. A program that answers for a model prints lines of JSON: read `kits/openai/openai.py` before you write one.
What takes a second or more to open, such as a browser or a login, or must outlive one call, is held by a process that the first call starts and that answers the others at a socket, as `mcp.py hold` in `kits/mcp`: it pays from the second call on. A call still starts a Python to reach that socket, 0.1 to 0.3 s on a busy Mac, so holding what opens faster gains nothing. No session ends that process: it ends itself after ten minutes with no request, so also after a kill, and one that finds its socket dead starts the next.
A request that ran out of time may have been done there: before a verb tries again, let it ask the server for the thing, or send a key that makes the second try the same one.
`try.py` runs it against a stand-in server on this machine, with a planted fault for each case: it closes in the middle, answers late, answers nonsense. The head of `kits/web/try.py` shows how `cargo xtask check` finds it.

## 10. The check

A scene plays events and returns what is wrong, or nothing. `Walk` is the agent with a clock and an outside that you hold: `.say("")` lets a person speak in the room, or in the ask that you name there, and it says `message 0 of ada.`, then `message 1 of ada.`: you give no words of your own, `.step(*event)` sends an event, `.give(name, value, error)` ends a call, `.open` holds the calls that run, `.command("/green x")` is a person, `.copy()`, `.tick()` and `.on` do what their names say, and `.furb.history` and `.furb.inbox` are what the model reads.

- Write one scene for each row of the table above that touches your kit, and for each refusal.
- Await your calls in the programs of a scene as an agent does. A `write()` that nobody awaits wakes the model by itself, and the scene then proves another thing.
- `PLANTS` holds `(fault, old, new)`: a real mistake put into your text, whose `old` stands there once. `xtask/check/kit.py` says which scene sees it. One that no scene sees means that the scene is missing or looks at the wrong thing, so repair the scene and never drop the planted fault.
- Plant the mistakes that you could make next month: the check of the person dropped, the old run believed, the setting read once.
- `laws(walk)` holds after each event of each random order. Put there what must never be, such as two runs of one command at once.
- An agent that is asked again and again with nothing new counts as stuck, and a person is asked. So a scene with several replies calls `.say("")` between them. Where a kit looks at files before the first reply, as `wishes` does, give those calls first: until then no reply is open. `_begun` in `kits/wishes/check.py` does so.

All that `check.py` may define. These names are taken, so a scene that is called `asked` or `files` breaks each walk:

| Name | What it is |
|---|---|
| `SCENES` | `{"what happens": function(texts, Walk)}` |
| `PLANTS` | `[(fault, old, new)]` |
| `PROGRAMS` | what a model may answer in the random orders. Without them they never meet your verbs |
| `COMMANDS`, `SAYS` | what a person may type there, as `/green make`, and what he may say |
| `laws(walk)` | after each event. `walk.law(holds, "kit", "what is wrong", ...)` |
| `asked(walk)`, `finish(walk)` | the same when a model is asked, and at the end, when all rests |
| `WRITES` | what a program of the kit writes when it ends well, by a part of its command, as `{"mcp.py brought": "{}"}`. Each other command writes `ok`, so a verb that reads JSON from its program needs a row |
| `WAKES` | how a command of a person begins that wakes the model, since that is what he asks for, as `("/green now=",)`. Any other one that does is a fault |
| `files(walk)` | the files that the kit finds, as `{path: text}` |
| `LINES` | what a line of a person means: `{"/green keep=no make": {"keep": False, "command": "make"}}`. Each verb with several arguments needs one |
| `WORDS`, `ALWAYS` | for `xtask/check/commands.py`: a word that fits an argument where any word of its type does not, as `{("unpin", "name"): ("port", "port")}`, and the arguments that an agent cannot leave out though a person can |
| `BEGUN` | the program that stands before each command in `xtask/check/commands.py`, for a verb that needs something to be there |
| `WINDOWS` | `{name: (program, function(window))}`, what the kit shows in the real window |
| `WINDOW_PLANTS` | `{name of a scenario: (old, new)}`, a fault for the kit's own `window.py`. `cargo xtask check window:NAME!` plays it, and the scenario must see it |

## 11. Before you land

1. `--play` the whole life once: use it, let it fail, `off`, `on`, `copy`, a compaction. Read what the agent reads.
2. Show the verb with its docstring alone to a fresh model and ask when it would call it and what it gets (`model-text` says how).
3. `cargo xtask check` proves what you touched. With no build, `cargo xtask check kit:NAME commands apart names size` says most of it. When `size` says that an agent carries too much, move what no model calls below the line, before you cut a power.
4. Write a skill into `skills/` when a verb needs more than its docstring: how to do the work well with it, and not what the verb does.
5. Ask one last time what a person sees of it: a kit that works in silence is one that nobody trusts, and one that tells each step is one that is turned off.
