# kits: each power in a folder of its own

Load the skill `kits` before the first edit, and for a part of the window the skill `window-widget` too. A folder with decisions or traps of its own has them in its `AGENTS.md`.

- `uv run -q --no-project -p 3.15 python -B check/kit.py NAME` plays its scenes, its planted faults and random orders in seconds, with no build. `try.py` plays its program against a stand-in.
- `agent.py` is read by each agent down to the line that begins `# What follows is in no text`, so its words cost as those of `text/` do.
- A program beside it runs on the `python3` of the person, which is 3.9 on macOS, with nothing installed. On macOS a script finds no `timeout` and no `flock`.
- A verb of the same name in two kits hides one of them in silence: `grep -n "def NAME" kits/*/agent.py` before you name one.
- A scene of one kit gives another one its settings by hand, so a new setting breaks it with a `KeyError` in a kit that you did not touch: `git grep -n '"folder": "/kits' kits/*/check.py` names these scenes.
- An agent that begins bare knows only what it is told (`start_agent(.., bare=True)`, and each one of `consult()`). A kit that tells something at a start or in a turn asks `getattr(me, "given", {}).get("bare")` first and tells it nothing. A scene gives that word to `created`, as `bare` in `kits/wishes/check.py`.
- `me` is one for all kits, and a word that two of them take there is read by both: `me.steps` of `learn` told `memory` that an agent had begun its work, and no scene of one kit saw it. `git grep -n 'me\.NAME'` before you name one, and play a new state once in a case of `check/breaks.py`, where all kits are on.
- Name the ask of a scene high, such as `ask99`: an agent that cannot go on asks people by the number of its row, and when both were `ask9` the walk said that an ask waits for itself.
- The scenes of a kit play it with few others. Before you land a change of what an agent is told, at a look, a start or a compaction, play the cases where all kits are on: `check/breaks.py folders` for `memory`, `shrinks` for `compact`, `skills` and `learn`, `bare` for each kit that tells something at a start. One landing of `memory` held in all its scenes and left the first two red on main for twenty minutes.
- A hook on `call` hears each kind of call, also one with no word, such as `reload`: give each of its words a default, as `def heard(kind, to="", *_)`. The scenes of the kit passed one without, and 64 of 100 random orders did not.
- In a scene two things of the stand-in differ from the machine: `*` in a pattern of `files()` also fits `~`, so a planted fault in a path of the home is hidden by a pattern such as `*/.claude`, and `check.py` has no `__file__`: name a file of the kit from the repository, as `kits/NAME/about.py`.
- A hook is run by `start()`, as a task of its own, so it acts after the statement that set it off: a count that a hook on `call` keeps is one short for the next line of the same program. Ask `calls` itself what is open. And `loop().call_later(seconds, f)` with an async `f` makes a coroutine that nobody awaits, and nothing says so: write `lambda: start(f)`.
