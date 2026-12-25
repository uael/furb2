# Drive furb from a script, from CI or from another agent

Everything that the window does goes through a session, and a shell reaches it too.

## One task, one answer

```sh
furb run "Which test here is the slowest, and why?"
git diff | furb run "Review this change. Reply with only the worst problem."
furb run --model opus/high "Repair the test that fails"
```

The answer goes to stdout, everything else to stderr, and nothing keeps running. The exit code is 0 when there is an answer. Otherwise it is another one, and stderr says why. The session of the task is kept, and the last line on stderr says how to reach it.

## The session of a folder

```sh
furb ask "What did you change since this morning?"      # waits for the answer and prints it
furb say "Look at the failing build when you are done"   # tells it, and goes on
furb say /recap                                          # a command, and what came of it
furb stop                                                # stops all that goes on there
```

These speak to the same session that a person has open in his window, so he sees each word.

A script that may be cut and run again gives its words a key. With the same key they count once, and the answer of the first time comes back:

```sh
furb ask --key "nightly-$(date +%F)" "Check the links of the documentation"
```

## Another folder, another session

```sh
furb sessions                                  # each session of this machine
furb --in 5b92db697f11 ask "How far are you?"  # one of them, from any folder, by its id or the name that you gave it
```

## All that happens, as it happens

`furb watch` prints one line of JSON for each entry of the session, the past first:

```json
{"entry": {"agent": "main", "row": 48, "at": 1798099098.24, "cause": 47, "said": ["say", "room", "", "", "Every test passes."]}}
```

With `--last 0` it prints only what comes from now on, and with `--last 50` at most 50 entries of each agent before that. `agent` is who it belongs to, `row` its place in the log, `cause` the row that led to it, and `said` what happened: its kind first, then its words. Those of a `say` are the ask that it belongs to, for whom it is, what it is about, and the text. Pass over a kind that you do not know, since kits bring kinds of their own.

## From Python, TypeScript or Rust

Copy one file beside yours: [furb.py](../clients/furb.py), [furb.ts](../clients/furb.ts) or [furb.rs](../clients/furb.rs). It runs the `furb` of your `PATH`, and it needs nothing else, but for `serde` with `derive` and `serde_json` in Rust. Your program keeps its own license.

```python
from furb import Session

session = Session()  # of this folder
for test in session.ask("Which tests take over a second?", "list[str]"):
    print(test)

news = session.watch()  # all that happens from here on
session.say("Make the first one faster, and say when it is done")
for entry in news:
    kind, *words = entry["said"]
    if kind == "say":
        print(words[3])
        break
session.stop()
```

```ts
import { Session } from "./furb.ts";

const session = new Session(); // of this folder
for (const test of await session.ask<string[]>("Which tests take over a second?", "list[str]")) console.log(test);

const news = await session.watch(); // all that happens from here on
await session.say("Make the first one faster, and say when it is done");
for await (const { said: [kind, , , , text] } of news) {
  if (kind === "say") {
    console.log(text);
    break;
  }
}
await session.stop();
```

```rust
mod furb;
use furb::Session;

fn main() -> std::io::Result<()> {
  let session = Session::of("."); // of this folder
  for test in session.ask::<Vec<String>>("Which tests take over a second?", "list[str]", None)? {
    println!("{test}");
  }
  let news = session.watch(0)?; // all that happens from here on
  session.say("Make the first one faster, and say when it is done", None)?;
  for entry in news {
    let said = entry?.said;
    if said[0] == "say" {
      println!("{}", said[4].as_str().unwrap_or_default());
      break;
    }
  }
  session.stop()?;
  Ok(())
}
```

`Session.named("red door")` is one from any folder, `Session.begin(".")` one more in a folder, and `sessions()` lists all. A type is named in the words of Python, such as `bool`, `list[str]` or `{"ok": bool, "why": str}`. Give an ask a key when your program can be cut and run again: the same key gives the same answer. What furb refuses is an error with its reason.

## What an agent did

```sh
furb log                # all that the model of the main agent read and wrote
furb log judge          # the same for another agent
furb log main bash12    # what one call gave, by its name there
```

`--in` names another session here too.

## If you are an agent

- You need no other tool than your shell. Give `furb run` the whole task, with the paths, what counts as done, and the form of the answer.
- furb runs commands without asking. What you hand on runs with the rights of the user, so hand on nothing that you may not do yourself.
- For a talk of several turns use `furb ask` in the folder. It knows what was said before, and so does the person.
- An answer can take minutes. Give the call a long limit, or use `furb say` and look later with `furb ask`.
- To use furb as a model inside furb, or another agent inside furb, turn on the kit [acp](settings.md#acp): `furb say '/config kits.acp.on true'`.
