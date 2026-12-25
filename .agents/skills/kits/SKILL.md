---
name: kits
description: Use before you write or change a kit of furb (a folder in kits/ with a verb, a hook, a setting, a command, a part of the window or a program), and before you add to the core what only one feature needs.
---

# Kits

A kit gives furb one power, and furb is whole without it. This folder holds a small one that runs, `green`: it keeps a command true while the agent works. Read `green/agent.py` and `green/check.py` whole now.

See it run before you write yours. This needs no build, no daemon and no model, and takes seconds:

```sh
KIT="uv run -q --no-project -p 3.15 python -B xtask/check/kit.py"
$KIT .agents/skills/kits/green                      # its scenes, its planted faults, then random orders of events
$KIT NAME --only "WORDS OF A SCENE"                 # one scene of kits/NAME, while you write it
$KIT .agents/skills/kits/green --play "say(await green('make'))" hold "say('done'); await write('a', 'x')" "end true" "fail it broke"   # all that the agent reads, step by step
```

`--play` is the way to look at a kit as a model meets it. Play yours after each change, and read each line as an agent that knows nothing else.

## 1. Is it a kit?

Ask: does furb still work without it? Then it is a kit, however useful it is. `xtask/check/apart.py` breaks when the core names a kit.
When your kit needs something that the core does not give, look for the hook, the call or the `made` that gives it already. When there is none, add the general form to the core, one that a second kit would use in the same words, and never a door for yours.
Look at what stands in `kits/` first. A verb more on a kit that has the subject is better than a second kit about it.

## 2. The files

`cargo xtask new kit NAME` writes `kit.toml`, `agent.py` and `check.py`. With no build, begin from a copy of `green`. A name has small letters and `_`, and is no word of the core, also without its last `s`: `apart` is red then, and `git grep -i` names the places first.

`kits/README.md` lists each file, key, door, event and part that a kit can have. Read it whole before you write one: it takes ten minutes, and nothing of it stands again here. This is what the craft adds to it:

- The `title` of a setting is one to seven plain words, which the window shows in place of the key.
- `look.py` changes nothing of the person. The session runs it, so it works for a guest too. `kits/git/look.py` is one. Neither it nor the program of a model needs a `chmod`. One that a window starts by `Program()` does: without it the window tells `Permission denied`.
- Before a `window.py` load the skill `window-widget` for its code, and `window` for how it looks.

Beside what runs stand three files for who works on the kit:

| File | What it is |
|---|---|
| `check.py` | scenes and planted faults, with no model. A kit with a `window.py` and no `agent.py` has only `WINDOWS` there: `xtask/check/window.py NAME` plays them, and `kit.py` knows no such kit |
| `try.py` | the real program of the kit against a stand-in server |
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
- The types of a command, as `/green cargo test`, come from the annotation, else from the default, so give each argument one of them. An argument named `id`, `to`, `name`, `key` or `label` takes one word, and the text after it goes to the next one. A yes or no behind it takes nothing so: `/later ask12 no` asked for one named `ask12 no`, so a window sends `/later on=no ask12`.
- The first sentence in `COMMANDS` puts a verb into the list of people, in a few words. A second one says to them what it does, `"Keep a command true. It runs after each change"`, since the docstring is for a model. `cargo xtask check commands` fails on a listed word that says nothing.
- A name says what the verb does to a person who read no guide, as `drop_wish` and `pr_threads`, since names of all kits stand in one list and one program: `drop` or `account` says neither of what nor whose. When you change a name, `"old": "/new"` in `COMMANDS` still leads who types the old one. Look for the old word alone in quotes too, since a line can be put together, as `"/" + what`.
- Each name with no `_` in front that is no module goes to the agent, as a verb that it did not ask for. So `from asyncio import Event as _Event`, and `def _runs(...)`.
- A verb with nothing given is a look: it says what stands, what is used of it and the words that change or end it. People type the name alone to see where they are, and `/budget` took the bound on money away then, though its docstring said that what is left out stays. Only a value that somebody wrote ends a thing, and `None` stands for what he left out.
- What a verb returns is told to the person who typed it, so a `say()` of the same words beside it tells him twice. Say it only when a hook ends the thing by itself.
- An agent seldom prints what a verb returned. What it needs at a later step, such as the call that comes next, goes by `to_inbox`.
- What cannot be done raises `Refused` with the call that works, and with the real names in it: `` `cargo tset` is not kept. Kept true, …: `cargo test` holds ``. An answer such as `False` or "nothing found" is read as done.
- A question to a person gives him the acts to press, `await ask(typing.Literal["Take it", "Not now"], said, to="@people") == "Take it"`: a `bool` shows `yes` and `no`, which say nothing by themselves. When nobody can undo the yes, `[{"final": "why"}]` as the fourth argument and the same words as the last paragraph light no answer, as `_agrees` in `kits/store`. What he must judge stands in facts of two columns, and of a long text only its first rows with the way to all of it.
- What the text says must be true at each moment. `green` awaits the first run before it says "holds".

The words themselves are a craft of their own: the skill `model-text`.

## 4. State

```python
_kept = {}                                   # bad: empty after off and on, and a copy of the agent starts with none
_kept = vars(me).setdefault("green", {})     # good
```

Keep there what is true of the agent, in plain values. What stands in the calls, the asks or the history is read from there each time: a note beside them says something else after a copy or a compaction.
Read a setting where you use it. New settings replace `settings` and run nothing again, so `_BOUND = 60 * settings["minutes"]` at the top keeps the old value for ever.

## 5. Calls: all that is outside

What is outside goes through a call, so the daemon does it, a stop reaches it, and a scene can end it in any order. `open()`, `time.time()` and `random` in `agent.py` do none of that. A wait that must hold an ask open is a call: an ask for which nothing runs is asked again at once.

- A raise in `made` reaches the one who awaits, so check the value there.
- `before_reply=True` is only for what the model must have read before it goes on.
- What a person sends can name a thing that is still being made, as a picture that gets small: name it at his key, and let a hook on `message` and `ask` hold the reply until it is there, with an end of its own, as `_comes` in `kits/sight`. Never hold his message or his `enter`.
- A `made` in a loop binds each name that the loop changes, as `def made(got, path=path)`, since it runs later.
- What a verb starts and nobody awaits is told at its end and wakes the model. What a hook starts and nobody awaits is told only when it fails, under a name that says nothing. So await each call where you know what its end means, as `_again` does.
- An agent that begins hears `created`, then `set` for each value that differs from its default, all in half a second. So a look that begins at both finds the call of the first one in `calls` and awaits that, as `_told_by` in `kits/skills` does.
- A timer that nobody cancels keeps a program alive that nothing can wake any more. Cancel it when what it waits for ended (`_watch` in `kits/agents`).

## 6. Hooks

A call that a hook makes belongs to no ask, so its `by` is `None`. A fault in it goes to the inbox under the name of the function and stops nothing: the agent reads it, so a hook that fails at each event fills its context.

- A hook on the `done` of a call begins before the program that awaited it goes on. Let that go first, by a loop over `loop().ready`, and look at your state only then. Two kits that wait so see each other as ready, and each turned its 200 rounds at every end of a call: 400 of 460 callbacks of a step. So return above the loop when nothing of yours is open, but not at the end of the write by which a program takes something: it sets your state only once it goes on.

Ask three things at each hook:
1. **Whose event is it?** `names` holds the calls of the agent alone and `calls` those of all. `_wrote` looks in `names`, else each file that a kit writes for itself would run the tests.
2. **Who must know?** `to_inbox` tells it with the next request, and `unread = True` wakes. Each wake is a paid request, so wake only for what changes the next step: `green` wakes when a command breaks, and says that it holds again without waking.
3. **Is it a person?** What a person starts by a command is his to the end, and no model may be paid for it, so wake by `hearer(call.by).unread = True`, which is he himself then. Only where to wake the agent is what he asks for, as with a reminder, wake `asks["room"]`.

## 7. What a kit lives through

| What happens | What it does to a kit | In `green` |
|---|---|---|
| Two at once | two events come before the first call ended, and the older answer comes last | `_wrote` stops the runs from before this write. Two commands of a person run side by side as well: a verb that awaits several calls takes an `asyncio.Lock` for each thing, or off and on within a second ends off |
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

Reach it at the moment of use, by `if "threads" in kits:`, and do without it when it is off. A name taken from it at the top is one of a kit that may be off by now, or was off when yours began. When a verb of yours is nothing without the other, begin it by `await kit("threads")`, which gives it to this agent or raises why not.

When a kit takes in another one, gets another name or leaves:

- A kit that takes in another one keeps the names of its `state(..)` and of what stands in `me`. Its wraps then stand where the larger kit stands among all by name, so look at each kit between the two that wraps the same part: a foot of a view that had come later was now changed too, and a budget that had stood first behind the model stood behind `7 kits` and was cut in a narrow row. An open `View` of the older name closes once. Rename by whole words, since `own.` also stands in `shown.`, and play once that the older kit goes before and after the new one comes, with what it kept, in a second: `Hand` of `xtask/check/hands.py` takes `h.step(["kit", NAME, code])`, where an empty code takes it away. Its scenes meet the timers and the settings of the other: one that judges `w.clock` or gives settings whole is red, so name there what the other adds.
- While you draft a kit that takes in another one, others go on landing in the folder that will go, and a merge of file with file brings none of it: a repaired list of models was missing so, and four laws were red for two hours. So build it as a commit in a `git clone --shared` of main, the older folder taken away in it, and `git merge` main there before each play: a landing in that folder is then a conflict that names itself, and the draft is what `git diff --name-only FETCH_HEAD HEAD` lists. A merge file by file also met a main that moved between two files. Look for the older name too, by `git grep kits/OLD main -- xtask docs`: a new law in `xtask/check/hands/` planted its fault there, and the landing was refused for a file that the draft did not hold.
- A kit that gets a repository of its own is played there alone. `python3 xtask/check/outside.py --leaves FOLDER` keeps the names that it takes from furb, and refuses a private one: that needs another way in the kit, or a door that all may use.
- A kit gets another name by `mv` and never by `git mv`: the staged move takes the older folder out of the index that all share, and `cargo xtask try OLD --over DRAFT` then knows no such path. In the `furb.toml` of a person both names stand until each open session runs the newer build, and then the older one goes: so none of his settings falls back for a moment. A program that moves with it keeps its right to run, `100755` in `git ls-tree`: `git show` into a draft loses it, and each scene behind it is then red by `Permission denied`. What it kept stands in `state/<the older name>`, since a program runs in the folder of its kit.
- A line in a file that all share, such as that of a new kit in `CASES` of `xtask/check/doors.py`, goes to main with the next landing of anybody, there without your kit, and is red: write it right before your own landing. While somebody has that line open, put yours two lines away from it: the next line is a conflict too.
- A landing refuses a `kits/README.md` with more bytes than on main, after a minute of looks: compare `wc -c` before it, and shorten only rows that nobody has open in the shared tree, `git diff -- kits/README.md`, or it is refused once more.

## 9. A program of the kit

What `agent.py` cannot do, such as to open a connection, stands in a program beside it, as in `kits/web`. It says why it failed on stderr in words that the agent can act on, and exits with 1. A program that answers for a model prints lines of JSON: read `kits/openai/openai.py` before you write one.
What takes a second or more to open, such as a browser or a login, or must outlive one call, is held by a process that the first call starts and that answers the others at a socket, as `mcp.py hold` in `kits/mcp`: it pays from the second call on. No session ends that process: it ends itself after ten minutes with no request, and one that finds its socket dead starts the next.
A request that ran out of time may have been done there: before a verb tries again, let it ask the server for the thing, or send a key that makes the second try the same one.
`try.py` runs it against a stand-in server on this machine, with a planted fault for each case: it closes in the middle, answers late, answers nonsense. The head of `kits/web/try.py` shows how `cargo xtask check` finds it.

- A client of the socket takes a line only with its `\n` and joins again, since a daemon that ends cuts one in its middle.
- `while read -r one` of the shell leaves out a last row with no line break, as `json.dump` writes it: `read -r one || [ -n "$one" ]`.
- A program that lives on, as the server of `kits/voice`, reads nothing from the folder of its build after its start, since a later landing takes that folder away. It copies what it serves into the folder that the kit keeps in the session, or goes by the path of its start, unresolved.
- A program that a kit keeps running is found again by words of its command that never change. It runs `$session/.build/furb`, since the program that keeps it has no texts beside it after a landing. A clone in a check has none there: take `$FURB_BIN` then.
- A `Program` that ends by itself says so in its last line, and the window lets go of it at that line, since its end is told a moment later: what a person does between the two goes to a program that is gone.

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
| `WORDS`, `ALWAYS` | for `xtask/check/commands.py`: a word that fits an argument where any word of its type does not, as `{("unpin", "name"): ("port", "port")}`, and the arguments that an agent cannot leave out though a person can. One verb is played in seconds, where all take minutes: `python3 -B -c "import sys; sys.path.insert(0, 'xtask/check'); import commands; print(commands.one('install'))"` |
| `HIS`, `TELLS` | the same: `HIS = {verb: ""}` names what a person alone does, which refuses a program before its first call. `TELLS` names a verb of these that answers him with more than `done` |
| `BEGUN` | the program that stands before each command in `xtask/check/commands.py`, for a verb that needs something to be there |
| `WINDOWS` | `{name: (program, function(window))}`, what the kit shows in the real window |
| `WINDOW_PLANTS` | `{name of a scenario: (old, new)}`, a fault for the kit's own `window.py`, or `(old, new, "agent.py")` for another file of it. `cargo xtask check window:NAME!` plays it, and the scenario must see it |

## 11. Before you land

Above a load of 100 play it by `cargo xtask try kits/NAME --cloud -- 'cargo xtask check kit:NAME'`: GitHub says it in a minute where this machine had no verdict after ten.

1. `--play` the whole life once: use it, let it fail, `off`, `on`, `copy`, a compaction. Read what the agent reads.
2. Show the verb with its docstring alone to a fresh model and ask when it would call it and what it gets (`model-text` says how).
3. `cargo xtask check` proves what you touched. When `size` says that an agent carries too much, move what no model calls below the line, before you cut a power. Before the first landing of a new kit play `commands`, `names`, `faces`, `lessons` and `skills` by `uv run`, each in seconds: `kit` holds without them. A Markdown file beside the kit is refused, so what an agent reads for one task is a skill of it.
4. Write a skill into `skills/` when a verb needs more than its docstring: how to do the work well with it, and not what the verb does.
5. Ask one last time what a person sees of it: a kit that works in silence is one that nobody trusts, and one that tells each step is one that is turned off.
