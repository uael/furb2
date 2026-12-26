---
name: lessons
description: Use when something in furb broke or came back, or a test failed for a reason that was not expected, before you repair it.
---

# Learn from a mistake

A name behind `old:` is a file of the furb before this one, kept for its worked example: `git show 852188e4a:PATH` prints it.

A repair ends one case. A lesson ends the class: after it the same mistake cannot be made, or is seen before it reaches a person. A sentence that says "take care" is neither.

`check/laws.toml` holds each cause that was found so far, the laws that hold it off and the gaps. Ask it first, by the file or a word of what broke:

```sh
git grep -n -i forget -- check/laws.toml check/stories.toml      # the laws and the stories that name it
```

## The steps

1. **See it again.** Get the smallest thing that shows it, before you read much code: a scene (`check/kit.py`, `check/engine.py`), a walk (`walk(seed)` there), a play on the real program (`check/play.py`), or the log of the session (`furb log NAME`). It must show each property that was told. When you cannot, you do not know the cause yet: say so, and rule nothing out. A window or a session that stands still before a person stays as it is until you have read its state, its processes and its log: once it is ended the only proof is gone.
2. **Find the first wrong decision.** Go back from the symptom, and ask at each step "was all still right here?". Stop where it was right before and wrong after. You stopped too early when the cause is a line, a person, an agent, "a race" or "the load": ask once more what let that line be written, or that race happen.
3. **Name the class.** Look for it among the causes of the list. Most faults are an old cause at a new place, and then the list already says what holds it off elsewhere. A new cause is one sentence that names no file.
4. **Take the place away.** Go down the ladder of the skill `rust`, and take the first step that can hold: no code where it could stand, a type, one door, a check of the pure core, a run of the real program. A second repair for one cause means that the decision behind it is wrong: change that, and not the code again.
5. **See the case fail** on the code of now, by the law that you meant and not by a crash. Then repair, and see it hold. Then put the fault back as a planted one, so that the case is known to see it later.
6. **Look for its brothers.** Search all of furb for the cause and not for the words of the case, the open edits too. Repair each, or write it down as a gap with its owner.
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

*The class.* The list had it as `copies`: one truth stands in two places, and one of them is old.

*Take the place away.* No count is kept. It is computed from both lists at each reply, so nothing can be old:

```python
def _same():
  return next((n for n, (old, now) in enumerate(zip(sent, history)) if old is not now), min(len(sent), len(history)))
```

*The case.* The walks got the law `asked`: a model is asked with the turns that its agent has. The line from before is a planted fault of `check/engine.py`, and that law sees it.

*Its brothers.* Who else notes beside the turns what a model has read? `kits/memory` did, and a copy of an agent took a rule for known that it never read. It now looks at the turns themselves.

*The entry*, as it stands in `check/laws.toml` now:

```toml
"What a model reads is what its request held, and no list beside it says so" = "rust: what_a_model_read_is_folded_from_its_requests"
```

## The entry

- Each law is a line below its cause, with what holds it: `engine: ` or `kit: ` and the words of a law that has its planted fault in `check/engine.py` or in the `check.py` of a kit, `rust: ` and the name of a test, `story: ` and the name of a play, `year`, `bounds`, or `shape: ` and why the fault cannot be written. `check/wall.py` names a holder that is gone.
- `""` is a gap: what can still happen. An honest gap is worth more than a law that nothing proves, and `check/wall.py` counts them.
- A law is one sentence in the present that a reader can judge. It names no date and no incident. One that a story says in its own words stands in `check/stories.toml` alone.

What code cannot hold goes to the first place that `AGENTS.md` names, and there once. What each person who uses furb needs stands in `crates/furb-agent/text/` or in a kit, and nothing about this repository does: each of them would pay for it at each reply.
What a person points at is a sample and no list. Say which rule it breaks, judge the whole part by that rule and by its neighbors, and repair all of it before he looks again.

## Before you say that no old mistake comes back

An old cause comes back at another place, so a check of the old symptom stays green. Give each area of furb to one auditor with the whole list of causes. He shows each gap by a probe
on the real program and names the line behind it. Six of them found about 90 gaps in half an hour, while each check held.
When furb broke the project, the settings or the kit of somebody, repair furb: a change of his files hides the fault from everyone else who has it.
A commit takes the cause away and never hides it. A fault that keeps a person from his work is the one exception: free him first, by a workaround if needed, and commit the repair of its cause in the same go. When you cannot, say what holds the cause in place and who can remove it. Who tells a person of a fault says what comes next, how sure the repair is, and why it cannot come again, each with the run or the line that shows it.
A repair of what others make, such as a crate, is committed alone with the case that shows it, so its makers can take it as it stands.

