---
name: review
description: Use before you review a change, a branch, a merge, a kit, a design or a skill of this repository, and before you call a change of your own ready to land.
---
# Review
A review finds what every green check leaves out. A check plays what its author thought of, and so does a reader who follows the diff from top to bottom.
Thirteen faults once stood here while all checks held. Each came from one kind of look, and none from reading harder. The looks stand below.

You hand over findings, not a feeling: each with the input that shows it, run by you. "Looks good" with no word on what you ran is worth nothing.

## What to read, in this order
1. **The request.** What must a person or an agent see afterwards that they did not see before? Write it in one line. A change that is right and does not give that line is a finding.
2. **The decision that it touches**, in the skill `design`. A change that takes back a decision says so, with the case that the old one did not know. Else the old fault comes back.
3. **The diff with whole functions**: `git show -W <commit>`, and `git diff -W main...<branch>`. The fault stands more often on a line that did not change, below one that did.
4. **Who else holds what changed**: each caller, and each other place that writes the same file, row, field of `me` or name. `grep -rn` the name over `crates kits xtask`, since a kit reaches into the engine by name and no compiler tells you.
5. **The check that came with it, last.** It tells you what the author thought of. So write your own list of cases before you open it, and look at the ones that it lacks.

## Walk each state against each event
Take each piece of state that the change writes, and ask at each event what stands there afterwards. Do it on paper, for all of them: the one that you skip as clear is where the fault is.

| Event | Ask |
| --- | --- |
| A kill between two writes of one act | Which of the two stands, and what does the next start make of it? |
| The same request again, since its answer was lost | Does it act twice? Does the second one get the first answer? |
| A stop: before it began, while it runs, while it waits | What did it leave running, and whom does the end of that wake? |
| An answer that comes late | Is who asked still there? Is the kit still on? Did the state move on since? |
| A copy of the agent | What did it take along that belongs to one alone: a name, a count, a claim, an open question? |
| Another hand: a person, a second agent, a second session | Who wrote last, and did he know what he wrote over? |
| Nothing, one, very many | No file, no new line, an empty answer. Then ten thousand, and a line of a megabyte |
| The whole opens from an older copy of it, on this disk or another | What was open then and ended since: does it run twice? What ended or was deleted since: does it live again? What was made there and stands in no log: is it missing? Does the agent hear that it went back? |
| Something slow or gone: disk, provider, git, network | Who waits behind it, and for how long? |
| A word that nobody knows, from a newer client or an older log | Does somebody say no, or does it hang? |

## The looks that found what the checks did not
| Look | What stood there |
| --- | --- |
| Find each act that makes two writes, and kill between them | A command that was stopped went on writing after the restart |
| Ask where a thing counts as read: when it is queued, or when its reader has it | An agent wrote over an edit that it had not seen yet |
| List the states that the simulated world does not have | A file that a person had removed came back |
| Give each verb the thing that must never end | `/stop room` ended the room |
| Ask what the cleanup itself waits for | A cleanup waited for what it was to clean up |
| Ask in how large a place a name is the only one | `command13` of one agent was taken for `command13` of another |
| Turn each kit off, by default and by hand, with its work under way | "Off at first" and "turned off" were one state, and an open call had no owner |
| Find one thing that two hold | The stop of one ended it for the other |
| End it through another door than the usual one | `furb ask` after a stop took another way |
| Ask what an act left to run | The end of a command woke a model that nobody wanted |
| Take each sentence of the text that a model reads as a claim, and run it against a slow provider | A statement did not run when the text said that it did |
| Play each kit in the daemon, not only in the simulated world | Its calls had no answer there |
| Send what nobody expects | It got no verdict, and the sender waited |

For each look, name the places in the change where it applies, then write one probe for each place: `.agents/skills/testing/probe.py` asks the real program with no build. Give each probe a control, or a broken probe reads as a finding. The best one is the revision before: what broke there too is no fault of this change.

Under `read_only()` a probe is written by `bash('cat > "$TMPDIR/probe.py"', stdin=text)`, and `uv run` takes a cache of one's own: `UV_CACHE_DIR="$TMPDIR/uv" uv run -q --no-project -p 3.14 python -B "$TMPDIR/probe.py"`.

## Find the class, then search for it
A fault that you found stands seldom alone. Say in one sentence what was believed and is false, such as "a pipe is well when its last part is". Then search for each other place that believes it, and report them as one finding with a list.

## What a merge hides
A merge with no conflict is a text that nobody has read. Both sides were right, and each check of each side held.
Look at what the merge itself decided with `git show --remerge-diff <merge>`, then at each function that both sides touched since they parted:
- **Two definitions of one name.** Python takes the later one in silence, and the repair in the first is gone. `cargo` refuses it in Rust.
- **A match that lacks the new case.** One side adds a kind, the other a `match` over the kinds. `_ =>` in Rust and `case _` in Python take it, and say nothing.
- **An argument that moved**, or a new one before it. Two of the same type change places, and it still compiles. One that went leaves the default of what is called: a bound of 5 s became one of 120 s, and no line said so.
- **A new name that hides an old one.** One side gave a function a parameter `talk`, the other called the verb `talk` of the engine inside it. So a parameter or a local of a kit never has the name of a verb.
- **Two repairs of one fault.** Two hooks ran twice. Each side removed another one of the two, and after the merge none was left.
- **A planted fault with no place.** The text that it changes is gone, so it proves nothing. `xtask/check/orders.py 600 1` names it.

## Larger than its idea
Say the idea of the change in one sentence and compare. When the diff is larger, the finding is the smaller diff that does the same, written out.

## A finding
Order them by what a person loses: work that is gone or done twice, then a wrong answer, then a wait, then words. Leave out what `cargo xtask check` says by itself, and what is only your taste.
Each one says, in this order:
1. **what goes wrong, for whom**, as the title, and the place by its file and function;
2. **the input** that shows it, small enough to run;
3. **what came and what should have come**, from your run and not from your reading;
4. **why no check saw it**, since that is the second thing to repair;
5. **the smallest repair**, and the other places of the class.

What you could not show is a suspect. It stands apart, with what you tried. Mixed into the findings, one that turns out false costs you the others.
At the end say what you did not read or run. A reader takes silence as "it is fine".

### One worked through
The change made the first answer faster: the script of `kits/rewind` that keeps the files before an agent works no longer walks a repository inside the folder. One line of it:

```sh
{ printf '.\n'; grep -zv '/$' "$GIT_INDEX_FILE.new" | xargs -0 -r du -k -- 2>/dev/null | awk ...; } > "$GIT_INDEX_FILE.paths"
```

1. *Nothing, one, very many.* The list holds the files that are new to git. With none of them, `grep` prints nothing, and it ends with 1, since it selected no line.
2. *Who runs it?* Not a terminal: `_shell` makes it a command of furb, and furb runs each command with `pipefail`. So the pipe has failed, and under its `set -e` the script ends there.
3. *The probe*: a repository with one commit and no new file, and the script as furb runs it.

   ```
   sh -c "$script"                  the tree that it kept
   bash -o pipefail -c "$script"    exit 1, and nothing kept
   ```

4. *The control*: the revision before holds on the same repository, under both shells. So it is this change, and not the probe.
5. *Why was the check green?* `kits/rewind/try.py` ran the same script with `sh -c`. With the shell of furb in its place, `weeks`, a case that it had already, breaks at once.

What went to who repaired it:

> **Going back brings no file back in a repository where git knows every file.** `kits/rewind/agent.py`, `_KEEP`.
> Input: a repository with one commit and nothing new, then one message. The script ends with 1 at `grep -zv` and no tree is kept. It should keep the tree of the commit.
> The revision before kept it. `try.py` runs the script with `sh`, which has no `pipefail`, so its case `weeks` held.
> Repair: `|| true` behind that pipe. In `try.py`, `bash -o pipefail`, a case with nothing new, and the old line as a planted fault. Same belief: each other `grep` in a pipe of a script that a kit runs.

The bad form of it: "The grep in rewind looks fragile, maybe handle the empty case." It names no input and no loss, so it waits until a person loses his files.
Two agents then repaired this one within minutes of each other, in two ways, and the merge of both had to be read by hand. So say at once who repairs a finding.

## Work that was made without its craft
What an expert of that craft would not take is shown to nobody as a change or a pull request. Judge it file by file, with the skill of that craft in hand, and one verdict for each: it stands, it needs a repair, it is written again. That its checks pass keeps nothing: they prove what it does, and never its form.
After some twenty changes of `crates/furb-agent/text/engine.py`, read it whole once, as a model does, and list each truth with two homes, each word with two meanings and each part that the wrong owner holds. Single repairs never show what the whole has lost.
After each change of the engine or a kit, look at its whole file for what the change lets go, such as a branch, a parameter or two functions that are now one. Take that away in the same landing, and look again until you find nothing.
When a small wish needs a large change of a part that stands, read the decision behind that part again before you review the lines.

## A design
A design is a list of claims. Give each one the event that would break it, from the table above, and play it by hand to the end. "It goes on after a restart" is no claim before you know what stands on disk at each line.
- What does it promise that no mechanism in it gives? What does it hold that no person asked for?
- Which number does it rest on, and who measured it? Multiply it out with the skill `measure`.
- Does it have two places for one truth? One of them will be wrong after a kill.
- Which older decision does it take back, and is the case that made that one still true?
- What is the smallest thing that gives the same to a person? If that was not weighed, it is the first finding.

## A skill, or a text that a model reads
- Run each command that it names, and `grep` each name. A name that is gone costs its reader more than no skill.
- Ask of each line which decision it changes. A line that every agent follows already, or that tells what happened and not what to do, goes.
- Does the description hold the words of the task as somebody would give it? If not, it never loads.
- Does another skill say it too? Then one of them is wrong next week.
- Give one small real task to two fresh agents, one with it and one without, and write down before what you will judge. What did not change the work is not taught.
- The repository is public: no name, no private path, no words of a person.

## Your own change
You read what you meant and not what stands there. So take your own list of cases and ask of each: did I see this one fail before the change? The skill `testing` says how. For most changes this is enough: a second reader at each landing costs more time than it saves.
When a person will see the change, when others build on it, such as a contract, or when no check can judge it, such as a design or a text that a model reads, let an agent that knows nothing else judge it too. Give it the request and the diff without your reasons: they would lead it past the fault as they led you.
