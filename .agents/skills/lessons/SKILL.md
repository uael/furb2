---
name: lessons
description: Use when something broke, a test failed for a reason that was not expected, an agent did the wrong thing, or a person had to say the same thing twice, before you repair it, and when you write what a mistake taught.
---

# Learn from a mistake

A repair ends one case. A lesson ends the class: after it the same mistake cannot be made, or is seen before it reaches a person. A sentence that says "take care" is neither.

`xtask/check/lessons.toml` holds each cause that was found so far, the laws that hold it off and the gaps. Ask it first, by the file or a word of what broke:

```sh
uv run -q --no-project -p 3.14 python -B xtask/check/lessons.py forget      # the causes and laws that name it
```

## The steps

1. **See it again.** Get the smallest thing that shows it, before you read much code: a scene (`xtask/check/kit.py`, `xtask/check/orders.py`), a walk (`xtask/check/orders.py --walk N SEED`), a case on the real program (`xtask/check/breaks.py`), or the log of the session (`xtask/check/log.py`). It must show each property that was told. When you cannot, you do not know the cause yet: say so, and rule nothing out. A window or a session that stands still before a person stays as it is until you have read its state, its processes and its log: once it is ended the only proof is gone.
2. **Find the first wrong decision.** Go back from the symptom, and ask at each step "was all still right here?". Stop where it was right before and wrong after. You stopped too early when the cause is a line, a person, an agent, "a race" or "the load": ask once more what let that line be written, or that race happen.
3. **Name the class.** Look for it among the causes of the list. Most faults are an old cause at a new place, and then the list already says what holds it off elsewhere. A new cause is one sentence that names no file.
4. **Take the place away.** Go down the ladder of the skill `rust`, and take the first step that can hold: no code where it could stand, a type, one door, a check of the pure core, a run of the real program. A second repair for one cause means that the decision behind it is wrong: change that, and not the code again.
5. **See the case fail** on the code of now, by the law that you meant and not by a crash. Then repair, and see it hold. Then put the fault back as a planted one, so that the case is known to see it later.
6. **Look for its brothers.** Search all of furb for the cause and not for the words of the case, the open branches too. Repair each, or write it down as a gap with its owner.
7. **Write the entry**, and put the lesson where the next one meets it.
8. **Play it back.** The same agent, with the same task and what stands there now: could it still do it? And does what you added stop someone who does right?

## One fault, from the symptom to the law

*Symptom.* After `forget()` an agent ran its last program a second time.

*See it again.* A scene: a model answers with `forget(...)` that keeps the first turn, then is asked again. The past of the agent is right. What the next reply is *asked with* is the old past, so the model goes on from there. Each random walk had compared the past of the agent, and none had looked at what left furb.

*The first wrong decision.* The engine sends only the turns that the provider does not have. To know how many it has, it kept their count, and trusted that count while the first turn was the same:

```python
same = len(asked) if asked and asked[0] is history[0] else 0      # before
```

Not `forget()` is wrong, which one would repair first. The count is a second truth beside the turns, and each thing that changes the turns has to remember it.

*The class.* The list has it as `copies`: one truth stands in two places, and one of them is old.

*Take the place away.* No count is kept. It is computed from both lists at each reply, so nothing can be old:

```python
def _same():
  return next((n for n, (old, now) in enumerate(zip(sent, history)) if old is not now), min(len(sent), len(history)))
```

*The case.* The walks got the law `asked`: a model is asked with the turns that its agent has. The line from before is a planted fault of `xtask/check/orders.py`, and that law sees it.

*Its brothers.* Who else notes beside the turns what a model has read? `kits/memory` did, and a copy of an agent took a rule for known that it never read. It now looks at the turns themselves.

*The entry*, under the cause `copies`:

```toml
{ law = "After forget() a model is asked with its new past.", case = "xtask/check/orders.py a model is asked with the turns that it had before it forgot" },
```

## The entry

- `held` is a law with what holds it: `case`, a scenario or a planted fault by its exact name, that of a kit as `kits/NAME/check.py SCENE`, or `at` with `line`, a line that makes the fault impossible, or `never`, a pattern that must not stand in `in`, with a `sample` that it finds. With `instead` and `case`, `--plant` breaks the line and proves that the case sees it. The line stands in one file of `at`: the `PLANTS` of a kit spell its lines too, so take a longer piece than they do.
- `gap` is what can still happen: `law`, how to `see` it, and the `lane` that repairs it. An honest gap is worth more than a law that nothing proves.
- A law is one sentence in the present that a reader can judge. It names no date and no incident. `once` alone says how it looked.

## Where a lesson stands

Take the first place that can hold it, and only that one.

| Place | When | Not when |
|---|---|---|
| A type, or code that is gone | the mistake has a form that a compiler or an absence can refuse | |
| A check, with its planted fault | code can see it, and only then | it needs taste |
| The refusal or the docstring of the thing | who calls it wrongly reads it at that moment | the caller never sees it |
| The `AGENTS.md` of a folder | only who works in that folder needs it, such as an invariant or a trap of its code | several folders need it, or it is needed before a file there is open |
| A skill | a craft or a procedure that several folders need, before the first edit | each task needs it |
| `AGENTS.md` | each task here needs it, and no other place can hold it | anything above can |
| `crates/furb-agent/text/` or a kit | each person who uses furb needs it | it is about this repository: each of them would pay for it at each reply |

Then take away the line that misled. Two texts that disagree are the next mistake. When a check holds the lesson now, the sentence that asked for it goes too.

## When a person says a thing twice

The second time is a fault of furb or of its texts, and never of the person. Find where the first time went:

| What happened | What to repair |
|---|---|
| Nobody wrote it down | keep it at once, with the kit `wishes`, and find why it was passed over |
| It stands somewhere, and the agent never read it | its place or the description that should have loaded it. Do not write it a second time |
| The agent read it, and another line said otherwise | the other line |
| The agent read it, it was clear, and it did otherwise | write no louder text. What code can see gets a check. What needs judgment becomes a trigger with the question to ask then |
| It was done, and broke again | the proof: it ran on a toy, or not since. Run it on what the person uses |

Then do the whole of what was asked, and answer with what will keep it so.
What a person points at is a sample and no list. Say which rule it breaks, judge the whole part by that rule and by its neighbors, and repair all of it before he looks again.

## Before you say that no old mistake comes back

An old cause comes back at another place, so a check of the old symptom stays green. Give each area of furb to one auditor with the whole list of causes. He shows each gap by a probe
on the real program and names the line behind it. Six of them found about 90 gaps in half an hour, while each check held.
When furb broke the project, the settings or the kit of somebody, repair furb: a change of his files hides the fault from everyone else who has it.
A landing takes the cause away and never hides it. A fault that keeps a person from his work is the one exception: free him first, by a workaround if needed, and land the repair of its cause in the same go. When you cannot, say what holds the cause in place and who can remove it. Who tells a person of a fault says what comes next, how sure the repair is, and why it cannot come again, each with the run or the line that shows it.
A repair of what others make, such as a crate, lands alone with the case that shows it, so its makers can take it as it stands.

## Write it as a rule

A rule has a trigger, what to do, and the reason that lets a reader judge the case that you did not see:

> Bad: be careful with timers in kits.
> Good: cancel a timer when what it waits for ended, since one that is left keeps a program alive that nothing can wake any more.

Write no name, no quote and no date of who said it. Keep a number only when it decides something.
