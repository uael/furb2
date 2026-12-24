# kits: each power in a folder of its own

Load the skill `kits` before the first edit, and for a part of the window the skill `window-widget` too.

<<<<<<< HEAD
- `cargo xtask check kit:NAME` plays its scenes, its planted faults and random orders in seconds, with no build. `try.py` plays its program against a stand-in. Before you land a new verb, or one that now refuses in some state, play `commands`, `apart` and `size` too: they take seconds, and each was red on main for a while.
- `agent.py` is read by each agent down to the line that begins `# What follows is in no text`, and that line is never the first of the file. The start of an agent has no room for more tokens, so a new head is paid for by shorter ones of your kits.
- A program beside it runs on the `python3` of the person, 3.9 on macOS, with nothing installed. A script finds no `timeout` and no `flock` there. One that only reads is named `look.py`: `xtask/check/eye.py` turns a kit off in each flow when another program of it takes more than `json`, `sys` and `time`, since that can reach an account or the network. A `recap.py` took the whole kit `agents` away from them, and the window then said that no such command is there.
- The session itself starts the `look.py` that a window asks for: it needs the right to run and a `#!` line, and it finds the logs in `$FURB_SESSION`, since `TMPDIR` there is that of whoever began the daemon. What fails comes as `{"why": ..}`, and a `got.get(..)` hides that for good, so look at it once in the real window.
- `me` is one for all kits, and a verb of the same name hides the other one in silence. So does a private def: a kit that has its own `_place` calls that one also where it means the `_place` of the engine, and only a scene that reaches the line says so. `git grep -n 'def _name' -- crates/furb-agent/text` before you take a name. What a hook reads from `me` behind an `await` can be gone by then: put it into a name before.
- `agent.py` imports each module that it uses, `json` too.
=======
- `cargo xtask check kit:NAME` plays its scenes, its planted faults and random orders in seconds, with no build. `try.py` plays its program against a stand-in. For a new verb, or one that now refuses in some state, play `commands`, `apart` and `size` too, and one scene alone by `--only "words of its name"`.
- `agent.py` is read by each agent down to the line that begins `# What follows is in no text`, and that line is never the first of the file. A new head is paid for by shorter ones of your kits.
- A program beside it runs on the `python3` of the person, 3.9 on macOS, with nothing installed. A script finds no `timeout` and no `flock` there. One that only reads is named `look.py`: `xtask/check/eye.py` turns a kit off in each flow when another program of it takes more than `json`, `sys` and `time`, and the window then says that no such command is there.
- The session itself starts the `look.py` that a window asks for, which finds the logs in `$FURB_SESSION`: `TMPDIR` there is that of whoever began the daemon. What fails comes as `{"why": ..}`, and a `got.get(..)` hides that for good, so look at it once in the real window.
- `me` is one for all kits, and a verb of the same name hides the other one in silence. So does a private def that has the name of one of the engine: `git grep -n 'def _name' -- crates/furb-agent/text` before you take it. What a hook reads from `me` behind an `await` can be gone by then: put it into a name before.
>>>>>>> 5522857275c50993c05d0f74f93293227463e964
- An agent that begins bare knows only what it is told: a kit that tells something at a start or in a turn asks `getattr(me, "given", {}).get("bare")` first.
- A hook on `call` hears each kind, also one with no word: give each word a default. It is a task of its own and acts after the statement that set it off, so ask `calls` what is open and keep no count. Two hooks that write to one file end in any order: say which came first, as `_hang` in `kits/discussions/agent.py`.
- A hook that puts a call of its own before that of a program makes it by `a.space.run(talk, ..)`: then it belongs to the ask that waits. By the hook alone it belongs to none, so that ask waits for nothing that anybody sees and is asked again.
- `talk(name, command="/run ..")` ends once that agent has the command, and not once it ran. To wait for work of another agent use `ask(list[str], .., name, ["answer(await ..)"])`: its first program runs with no model. A reply that is under way there comes before that program, and one that is paused runs none, so a hook on `ask` there first stops or answers.
- `loop().call_later(seconds, f)` with an async `f` runs nothing and says nothing: write `lambda: start(f)`. Judge what a timer does again when it fires.
- A file of the folder can come with a project that somebody cloned, a list such as `.furb/wishes/list.toml` too. So a kit runs a command or code from there only after `await call("trusts", {name: text})` gave `""` for the very text that is about to run, and at a refusal of that call it runs nothing: `_looks` in `kits/mcp/agent.py`.
- A program ends with no event, so a hook on `done` that seeks an agent at rest looks again while `running` holds one, as `_over` in `kits/choose/agent.py`. At rest means that `room.unread` is false, and not an empty `inbox`.
- `commands` compares what a verb sends for a person and for an agent. A time in a call, or a call that only a person's door makes, is red there: send how long ago, and make the call by both doors. A word with no name goes to the first argument, so one that can be left out stands behind the others. What a person writes in several words is a plain argument, since `key=value` takes one.
- What a kit reads from a file is older than what the agent knows. Judge by the asks and calls of now, and take the file for what others did.
- What a verb changes in a list that wakes the agent goes into one write.
- In the log the word behind the kind of a call is its author, and null when a hook of a kit made it.
- After a landing your session runs the older kit until its link `.build` leads to the new one, up to two minutes.
- The same small change in each kit, such as a field of `kit.toml`, brings the rules of each folder into your past, some 45,000 tokens: let a `fork()` write it. `cargo xtask check settings` holds that each kit has a new field.

## Scenes and cases

- A name that you bind on a `Walk` can be one of its own, such as `ran`, `asked`, `said` or `open`: `git grep -n 'self.NAME' -- xtask/check/orders.py` first.
- What a kit does at rest comes only after the agent has answered: give a program that ends with `say()`, then `w.step("tick")`. While words of a person wait, the next reply opens at once and nothing rests.
- Name the ask of a scene high, such as `ask99`, and give a setting of another kit by hand only when you must: a new one of that kit breaks the scene by a `KeyError`.
- An ask that comes while a reply is open stands in the inbox: give one more reply before you judge what a copy or a compaction keeps. A person who speaks then gets a reply of his own beside it, and the program that you give goes to the last of them.
- The clock stands until you move `w.now`. One process has one engine, so a second `Walk` ends the first, and `w.copy()` begins a copy with the model `script`, whatever its source has, and `me` keeps what the first one set there: take a field away by `vars(w.furb.me).pop(name, None)` when its absence is the case. `*` in a pattern of `files()` also fits `~`, and `check.py` has no `__file__`.
- A timer that comes again never lets a random order rest: `PROGRAMS` and `COMMANDS` name only what ends. To go back to a moment, see `went_back` in `kits/schedule/check.py`.
- A scene plays few kits. For what an agent is told at a look, a start or a compaction, play the cases with all of them: `xtask/check/breaks.py folders`, `shrinks` and `bare`.
- A scene ends at what the agent sends. That a refused call did nothing shows only on the real program, by the file or the setting that it would have changed.
- A case on the real program turns a kit on for each agent by `/config kits.NAME.on yes`: `/kit NAME` gives it to the first one alone, and the others then do nothing and say nothing.
- A script in place of the model that seeks a word in `history` looks through all of it, since each kit puts turns of its own behind.
- A `try.py` that begins real sessions gives them a copy of `text`, `interpreter`, `window` and `kits`, without `*.part`, and never the tree.
- An `until` finds its words also in the code of the script, which the window shows while it runs. Wait for words that only the result holds. Play a new script once with `wait=4` and `text=1`, since one that raised is asked again for ever.
- What a kit really sent stands in the log of that session: `eye.py words NAME a.py`, the steps, then `sqlite3 -readonly /tmp/furb-eyes/NAME/*/sessions/*/AGENT/log "select row, kind, said from entry"`.
- A scene that gives an ask to an expert of `team` or to a kit that loads `git` finds no open reply until the look at where git stands ended: give those `bash` first.
- In an opened program a question is drawn by the widget `call ask` with `named=True`, also when it stands on rows of its own, so a wrap that leaves early for `named` shows nothing.
