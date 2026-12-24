---
name: design-files
description: Use before you change or judge how an agent of furb reads, shows or writes files: Text, a show, write() and what it refuses, exit codes, or how much one output holds.
---
# Decisions: how an agent reads and writes files

A wall never takes a power that models use: an engine of 6,000 tokens that empowers wins over a small one.

| Option | Weight | Why |
|---|---|---|
| **`Text` with its shows in the core** | 95 | The program holds the whole file, and the model reads the lines that it asked for. Each agent has it from its first line. |
| The same in a kit | 55 | An agent without that kit reads whole files again. |
| `print` of a file and `edit(path, pairs)` | 40 | Each look costs the whole file, and no change by lines is possible. |

- A show is a function from the lines to their numbers, so a model writes its own, and `bash(command, show=...)` takes the same ones.
- `write(text)` shows what changed since the read, and numbers alone for a change that the program spells, that an earlier one spelled over more than 80 letters, or that stands above it already (88): that echo was up to 9 % of all that an agent read. Numbers for each change (40): nobody has read what code made.
- A write says how many lines the file has and at which it changed, or that nothing changed (88). `0 of 44 lines` (20) was read as a write that did nothing.
- A write that makes a file of Python none says so at once, with its fault and the lines around it, also when the program spelled them (88). By the next run alone (45): it is a reply later, and that run can be minutes. For a new file or another language (40): a part or a template is no fault, and only Python has its parser here.
- It carries the digest of the text that it was made from, and is refused when the file is gone, or holds another one that differs at the same lines, which the fault then shows. When the file changed at other lines alone, the change goes onto it as it stands, and the agent reads so (88). Refused at each change (45): five of eleven refused replies of small models were this. A look at a part of a file gives no right to write it.
- Each write takes a lock on the folder of the file while the new text takes its place (92), so two sessions never lose a change of each other. A file of locks in the home (65) is missed by another home.
- An editor of a person takes no lock. So the new file and the old one change places in one step, and a text that nobody expected there goes back.
- `write(path, text)` makes a file, and it is refused over one that the agent never read. What a command printed counts when all of the file stands in it (88): five of five Sonnet read by `cat`, and one more sentence in the docstring (30) changed none of them.
- A change whose `old` begins with an indent and stands there more than once takes the one place where a line begins so (84). To refuse it (50) cost a reply for a text that was no doubt.
- A show can be a pattern alone, so `show="error"` is `show=grep("error")` (90).
- What `await bash(..)` alone wrote is told although nothing printed it: up to 500 characters whole, and of more the count of its lines with the name that holds them (86). Silence (30): agents ran the command again to read it.
- `ok=None` takes each exit code, for a run whose failure is a result, as a test (88).
- `await bash12.so_far()` gives what a command wrote while it runs (88). Each new line in the turn (20) is paid whether anybody wants it or not.
- **Exit 1 says that a search found nothing only when the last step is a search and nothing else in the line can have failed (88).** To forgive none (64) stopped 34 good programs of a day. A word of a search anywhere in the line (0) let a failed `npm test -w app` pass.
- A `Text` knows the folder in which it was read, and what it was made from, also through `+` (90). By its path alone (0) a program that changed `me.cwd` wrote into another file of that name.
- A change of a text that stays, such as an `AGENTS.md`, is told by its words where a long line kept half of them, and else by its lines (86). By lines alone (45) a day cost 723,000 letters in place of 417,000.
- Two kits that give one verb: the later one answers, and all are told once with the setting that turns one off (87). Refuse the second kit (50): all else that it brings is lost for one name.
- A change of a text that is not there names the nearest line, so the next program can be right with no second read.
- `defined` takes a name, its parameters and a brace for a method, and the headings of a file whose path ends as Markdown does (85). To guess Markdown from its lines (30) fails: `# word` is a comment in Python.
- One output holds 40,000 characters (88). A longer file comes in parts of whole lines, whose head says `A PART of` and the call for the next one. A command shows both ends, since its verdict stands last. A bound of 12,000 saves 2.0 % of what was read and costs 4.5 % in new looks. A default by the kind of a command (30): no kind but a search passes 3 % of 161 million letters.
- A low count of uses cuts no power: `xtask/check/teach.py` gives a fresh model a real task and says which powers it used. It costs real use, so it runs only when it is named.
