# What the host must do for this engine

No session of today has to open in it: his word of 25 December. The events and the calls below replace all of today's.

## Events, each as [now, row, [kind, ..]]

| Event | When |
|---|---|
| `["set", code]` | the host puts something in place, at the start or later: `me.name, me.model = "main", "opus/high"`, `load("web", text, settings={..})`. A raise in it goes out, and the host takes the heap from before |
| `["run", code]` | a program that somebody else wrote. The engine answers with a call `["run", by, code]`, which gives it a name such as run12, and the host brings its text by `wrote` and `done`. /stop bash12 is `stop("bash12")` |
| `["say", who, text]` | words to this agent. who holds what they are about: `@ada about src/log.rs:12`. A name with @ is a person |
| `["ask", who, id, type, text]` | words that want a value |
| `["wrote", id, text]` | the next part of a program, in order and without a gap |
| `["done", id, value, error]` | the end of a call. A reply ends with the tokens that it used, after its last `wrote` |

## What moves into the host, each with its gain

- **First programs.** It sends them one by one as `run`, each once `runs` of the step before is empty, and holds `say` and `ask` until the last is over. Gain: no first programs, no setup and no order of an inbox in the engine.
- **A copy, a way back, a restart, a new build** are a log that is opened at a row. In a copy the host ends each open call by `done` with an error that names the source, and says who the copy is.
- **A step without an end:** it takes the heap from before, then `run` with `stop(name)` and `say` with the reason.
- **/stop of an ask:** it runs `asks.pop(id)` there, answers who asked, and says that nobody waits for it.
- **A call whose stop stands in the same step never starts.**
- **pause and resume of a call** stop its process and its clock. Of an ask to another agent, they are run over there.
- **Line ends:** a file with \r\n is read as \n and written back as it was.
- **Rows to messages:** between two rows named `turn`, all rows named `program ..` are the words of the model, and all others follow as what it reads.

## What the window reads

| Shown today | Where it stands now |
|---|---|
| the state of an agent | `runs`, `asks`, `held`, `news` and `clock` of each step: a reply is open, it works, it waits, it is paused, or it rests |
| what runs | the calls that are open, with `by`, the program that began each |
| what waits for whom | open calls named ask.., with their `to`, and `asks` |
| what a program printed, also that of a person | the call `["told", by, who, text]`, at once |
| the parts of the context, with their size | the rows in the call `reply`: a name and a text each |
| the commands of kits with arguments and choices | `commands` of each step: for each kit the signature of each def in its COMMANDS, then what stands there about it |

The commands of the core stand in the window, for each is one line of a program: /stop /pause /resume call their verb, /cd is `me.cwd = ..`, /model is `me.model = ..`, /clear is `forget((), "")`, /kits calls `kit()`.

A kit adds its part to a view of the core by a def in its window.py under the name of that view: the core draws what it holds, then what each kit gives for it. The engine knows nothing of it.

## A log that can be a test

It holds each event with its row and its time, the text of the engine, the kernel and each kit by digest, and of each call the kind and the program. Then a new text plays it, and holds when each step makes calls of the same names. The words of a call may differ.
