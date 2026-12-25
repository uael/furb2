# What the host must do for this engine

No session of today has to open in it: his word of 25 December. The events and the calls below replace all of today's.

## The image

The builder runs `kernel.py` as the module `kernel` in a new interpreter, imports there what each heap shall have at hand (`json`, `pathlib`, ..), calls `kernel.begin(engine)`, then `kernel.seal()`. Its one door out is `_furb.library(name) -> bytes`: `p` or `m`, then the text of a module that the image lacks, or nothing. Python hashes strings with a fixed seed and gives no warnings. The engine goes in as the model reads it, without comments and room (python-minifier with `remove_literal_statements`, `rename_globals` and `hoist_literals` off): its scenes and 1,000 walks hold in that form. Then `kernel.step(data) -> bytes` takes each event.

## Events, each as `[now, row, [kind, ..]]`

| Event | When |
|---|---|
| `["set", code]` | the host puts something in place: `me.name, me.model = "main", "opus/high"`, `load("web", text, settings={..})`, `load("web")` for a kit that goes, `me.anew = True` after a release. A raise goes out of `step`, and the host takes the heap from before |
| `["begin"]`, `["begin", state, names]` | after the sets of a new heap: at birth with nothing, later with what the call `begin` of the heap before gave |
| `["say", who, text]` | words to this agent. `who` holds what they are about: `@ada about src/log.rs:12`. A name with @ is a person |
| `["say", id, text, type]` | words that want a value of this type. The id is the name that the agent answers, one for each ask of all sessions: `ask12` of itself, `main.ask12` of another agent, `@ada.ask3` of a person. The text says who asks and that he waits |
| `["run", code]` | a program that somebody else wrote. The engine answers with the call `run`, whose id names it, and the host gives its text by `wrote` and `done`. Its first line is a comment with who did it, `# @ada`, since the agent reads it |
| `["wrote", id, text]` | the next part of a program, in order and without a gap |
| `["done", id, value, error]` | the end of a call. Of a program it is the end of its text, with the value null. With an error a program ends where it broke off, what ran stands, and the agent reads the error and is asked again |
| `["clock"]` | the time in `clock` of the last step has come |

## Calls, each as `[kind, by, ..]`

`by` is the program with its line, `reply3:12`, or nothing. The id of a call is its kind and its row: the first call of the event in row 7 is row 8.

| Call | Value that `done` gives |
|---|---|
| `["bash", by, command, stdin, timeout, cwd, ok]` | `[first line, output, code]`, the first line as `$ cargo test, exit 1`. The host judges: a code that `ok` lacks is an error with both ends of the output, but not 1 of a search that found nothing. `ok` null takes each |
| `["read", by, path, cwd, code]` | `[path, text]`, for a folder its names. With `code` it is a def, and its text is that code |
| `["write", by, path, text, cwd, before]` | `[path, text]` as it stands then. When the file is no more `before`, the host joins changes of other lines or gives an error that says so. For `furb://__main__/name` it sends `["set", "define(path, text, names)"]` first, for `furb://web/name` it writes the file of the kit and loads it, for `furb://furb/name` the file of the engine |
| `["ask", by, to, type, text]` | the value |
| `["kit", by, name]` | a line such as `web is on`, after its `load` |
| `["run", by, code]`, `["reply", by, model, same, rows]` | null, after the text. A reply keeps the first `same` rows of the request before and adds `rows`, each a name and a text |
| `["answer", by, id, value]`, `["answer", by, id, null, why]` | none: who asked gets the value, or why as the error |
| `["say", by, to, about, text]` | none. With no `to` it goes to the project: the sessions whose agents work in one folder. The daemon holds that list |
| `["stop", by, name]`, `["pause", ..]`, `["resume", ..]` | none. A name of the agent itself is done already. Of a call, the process and its clock end or stand. Of an ask, who owes it runs `stop(id)`, or who asked gets an error. No name is all |
| `["told", by, who, text]` | none: what came into the past, for the window at once |
| `["commands", by, kits]` | none: for each kit `{name: [parameters, ..]}`, each parameter as Python writes it, `"show=None"`, then what stands there about it |
| `["begin", by, state, names]` | none: the heap ends. The host makes a new one with the newest engine and kits, and gives both words to its `begin` |
| any other | what the kit that calls it expects |

## What a step gives

`calls`, `clock` (when a timer is due, or null), `me` (name, model, cwd, sent, idle, anew), and the names in `running`, `asks`, `held` and `news`.

## What moves into the host, each with its gain

- **A new heap** is birth, /clear, a compact and a release: one door. A release sets `me.anew`, and /clear runs `history.clear(); forget()`, both once `running` holds no `first`. The host may forget the log before a `begin`, or keep it as an archive. Gain: no engine has to play what an older one wrote, and no text changes in a living one.
- **A copy, a way back, a restart** are a log that is opened at a row, in the engine that wrote it. In a copy the host ends each open call by `done` with an error that names the source, and says who the copy is.
- **A step without an end:** it takes the heap from before, then runs `stop(name)`: the id of a `wrote`, the program of the call of a `done`, and else `stop()`. Then `say` with the reason.
- **A call whose stop stands in the same step never starts.**
- **Line ends:** a file with \r\n is read as \n and written back as it was.
- **Rows to messages:** the rows named `program ..` are the words of the model, and all others are what it reads.

## What the window reads

| Shown today | Where it stands now |
|---|---|
| the state of an agent | `running`, `asks`, `held`, `news` and `clock`: a reply is open, it works, it waits, it is paused, or it rests |
| the model, the folder, what is sent | `me` |
| what runs, beside its line | the calls that are open, with `by` |
| what waits for whom | open calls named ask.., with their `to`, and `asks` |
| what a program printed, also that of a person | the call `told`, at once |
| the parts of the context, with their size | the rows in the call `reply` |
| the commands of kits with arguments and choices | the call `commands` |

The commands of the core stand in the window, for each is one line of a program: /stop /pause /resume call their verb, /cd is `me.cwd = ..`, /model is `me.model = ..`, /kits calls `kit()`.

A kit adds its part to a view of the core by a def in its window.py under the name of that view: the core draws what it holds, then what each kit gives for it. The engine knows nothing of it.

## A log that can be a test

It holds each event with its row and its time, the text of the engine, the kernel and each kit by digest, and of each call the kind and the program. Then a new text plays it, and holds when each step makes calls of the same names. The words of a call may differ.
