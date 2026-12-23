---
name: design-feature-kits
description: Use before you change or judge one of the kits wishes, choose, rewind, guard, git, learn or ceiling: what people want, a choice put to them, going back, a say in commands, a diff or a pull request, learnings, a bound on what is spent.
---
# Decisions: the kits that serve a person

Read the section of your kit. What holds for each kit stands in `design-kits`, how a decision is taken in `design`.

## What a person wants

Nobody should have to ask twice. The kit `wishes`
keeps each thing that a person asked for, in his words, until a proof ends it. The core knows nothing of it.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| Where the list stands | A file of the folder, `.furb/wishes/list.toml`, which git ignores | 85. The sandbox of one agent (70): it goes with its session, and no other agent or window reads it |
| Two write at once | Each write names the text that it was made from, and is made again on a newer one | 88. A lock (40): an undone step or a copy holds it for ever |
| What may stand there | Only words that a person said, which the kit finds in what the agent read. A person is free | 90. What the agent makes of them (35): his meaning goes with his words |
| What he said elsewhere, as by voice | `wish(words, source="notes.txt")` takes words that stand in that file, and the list keeps its name | 84. Only what he said in this session (55): he would have to say the rest again |
| What ends a wish | A command with exit 0, kept with what it printed, or the word of who wished it | 92. The word of the agent (10): this is what made him repeat |
| What takes it back | His words, or his own `/drop` | 90. A reason of the agent (20) |
| A message that an agent passed over | It is told once, with the next turn that something else asks for | 88. A reply of its own when the agent comes to rest (30): 1.3 s and its tokens after each plain answer. A second model that sorts each message (25): it costs a reply each time |
| An agent that rests with open wishes | It is asked once for each state of the list, and `kits.wishes.push` turns that off | 82. Until all are done (30): a wish that waits on a person costs replies without end |
| A new session in the folder | It is told what is open, what holds always and that more was done, and waits for a word | 80. It goes on by itself (40): opening a window would spend |
| Worktrees | All of a repository have the list of its main folder, and each agent goes on with what was asked in its own | 86. A list for each worktree (45): what he asked in one is unknown in the next |
| What holds in all his projects | `rule1` in `$FURB_HOME/wishes/rules.toml`, only when he says that it holds everywhere | 84. Each rule everywhere (30): a rule of one project binds another |
| All that he said of one thing | Each message is a file in `.furb/wishes/said`, and `messages("wish3")` gives them whole, also from sessions that are gone | 88. The words on the list alone (50): what stood around them is lost |
| Who proves a wish that he did not hear | An agent, once it read `messages()` of it | 82. Any agent at once (40): it proves the few words that it knows |
| Who is a person | A name with `@`, but for `@furb`, which is furb itself | 95. Each name with `@` (0): a notice of furb became a wish |
| What the window shows | Under his message what is done, dropped or a rule. Over the input one line, when more than one is open or no message in the room says the one that is. A name such as `wish3` only on the chosen row of `/wishes` | 88. A line only for more than one (70): it hides what an earlier session left open. All of it at each place (20): one request stood there four times |
| Its name | `wishes`, with `wish`, `prove`, `drop` and `reopen` | 80. `tasks` (45): asyncio has that word, and a task is what an agent makes of a wish |

- `prove()` with no name runs each kept proof again, and a wish whose proof fails is open again.
- The exit code is read from the `Out`, never from a refusal: `bash()` raises nothing for a search that finds nothing or a pipe that was cut, and `test -f a.txt` once proved a file that was not there.
- A wish that is over is told with each text that was added to it, cut to its first words. Without them a new session left out half of what he had asked.
- A file that a person broke by hand is never written over, and the agent and the window say what is wrong in it.
- A part `hides` of the window says which acts are housekeeping of a kit, so its own files are no work that a person must look at.
- `check/ready.py sonnet wishes` shows it on a real model, and `check/window.py wishes` in the window through a lost session.

## A choice put to people

The kit `choose` does it, through the doors of any kit. It makes no new call: a choice is an ask to people, so the log, the room, the rights and
the first right answer are those of each ask.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| Where the answers stand | In the type, as `Literal[...] \| str`. Any client can offer them, also one without the kit, and his own words always pass | 85. In the text, as Markdown that the window parses (45) |
| Where the look of each stands | What it does, its preview, what is recommended and the deadline go beside the type, in the place of the first replies | 85. A new kind of call (30), which Rust would have to know |
| Several questions | Several calls, awaited together. The window shows all that is open as one card with a tab for each | 90. One call with a list (60): a second form for the same thing |
| The name | `choose` | 84. `question` (60), a word that the core needs for other things |
| When the card takes keys | Only after tab or a click. A person who types a message never answers by accident | 95. As soon as it shows (0): it takes keys that he types |
| What a digit does | It moves, and enter sends. A second click on the same answer sends too | 85. It sends at once (60): a slip cannot be taken back |
| When an answer goes out | One by one, so the agent goes on with the first at once | 85. All at the end (60) |
| Nobody answers | The agent waits. With `within`, its recommendation holds after that time, and both sides are told | 80. Always a time limit (30) |
| An answer with several parts, such as `{"ok": bool, "why": str}` | One part after another in the same card, with those already given above it. Backspace goes back | 88. All parts at once (70): more keys to learn, and a second form of the card |
| What moves when the card takes the keys | Nothing: the card and the input keep their height, so two presses at one place choose and answer | 90. A line of help that comes and goes (30): the second press met another choice |
| Another person was faster | The card stays until he goes on, and says who answered what. The words that he typed become his message | 88. The card goes (20): his next keys land in the message |

## Going back

A person or an agent goes back to a message, with the files as they were or not, or begins a copy there. Nothing is lost by it.

| Option | Weight | Why |
|---|---|---|
| **The same agent, by an event in its log** | 88 | Its name, its open asks and its links stay. What was left stays in the log, so going back is undone by going back. |
| A new agent at that moment | 55 | Each link to the old one breaks, and the person has to follow to another name. |
| Cut the log there | 0 | It loses what was left. |

- What the agent began since is stopped first (80), then the sandbox plays the log again from its first event (65 for a saved snapshot of each
  moment: play took 0.06 to 0.6 ms an event, and 1.92 s for 30,012 events). It hears in an event what is over and what still stands.
- The programs of that time are let go, and what a kit does for itself goes on (88). To let go of all (40) lost a skill that a message named.
- An agent has no moment before its creation, and nobody goes back to before an ask of another agent without its asker hearing it (82).
- An agent whose past does not come out again takes `/back <row>` from a person, and the text of its halt names that row (90). The core does it,
  since no sandbox is there to run a command. A new agent in its place (45) loses its name and what others asked of it.
- The event is in the core, since it cuts what is played. The files, the verb and the window are the kit `rewind`, so the core stays blind
  to them. The kit is not named back (40), since that is the word of the event.

The files, by git, in a store of its own beside that of the project (83). A commit or a stash of the project (58) changes what the person sees.

- They are kept from the moment that somebody speaks, and the model waits for that one second at most (88). What takes longer is read beside the reply,
  and counts when it is done before the first work: else that moment has no files, and who goes back reads why. To hold the first command (60) needs
  two kits that stop calls. Five seconds before each first answer (20) kept nothing in a folder with 55 repositories, whose files `du` walked.
- A repository inside is of its own: it is counted, and neither walked nor kept (90), as git leaves its files to it.
- A folder in which git tracks nothing keeps no files, even below a repository (90). A home that is a repository of its own, as for dotfiles, else has each folder
  in it read and stored as its work. The top itself always counts, so a repository with no commit yet keeps its files.
- Only what changed while the agent worked is taken back. What changed while it rested is of another hand and stays.
- What took long is tried again only after 20 times that time. With no git, or over 20,000 new files, the agent reads why nothing was kept.
- Each week has a store of its own, which needs that of no other week, and the four last that had work stay (82). So the oldest goes as a folder,
  with no count of what still uses it. One store with refs and `git gc` (68) packs better, and stops for good once the gc of the project took a
  file that a kept tree names. No collection (0) fills the disk. A return to what went is refused, and says so.
- A new file over 20 MB is not kept, since each change of a database would store it again (88). Its time and size are, so who goes back reads which
  of them changed and stay. A file that only git holds can go with the gc of the project.

A copy at a moment is the file of the agent up to that row. The agent itself goes back by an event and not by such a copy (88), since its name, its open asks and the way to undo it stay.

## A say in what commands do

A person needs a harness that he can trust with his machine and that waits for nobody without need. The kit `guard` holds both, and the core knows nothing of it.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| Where a command is stopped | At the event `call`, in the step that made it, so it never began | 90. A wrapper of `bash()` (48): `call("bash")` and the verbs of other kits pass it. A rule of the core (40): the core then knows of guards |
| What a yes does | Another command begins in its place, and the first ends by what that gives, so the program that waited sees no difference | 84. The core holds the call until the yes (60): one more state of a call, in the log and at each restart |
| What a rule means | Its words anywhere in the command, with `*` for any text. A rule that lets run means the whole command, so nothing rides along | 86. A pattern language (55): a person reads it wrong. A parser of the shell (50): never whole, and it looks safe |
| A program that hides what it does | `writes` names folders, and macOS holds each command to them | 82. A container (45): another machine, with none of his tools. Rules alone (30): they stop a mistake and no more |
| Who waits | Only what an agent commands. What a person commands himself, and what kits do for themselves, runs | 88. All (35): he is asked for his own word |
| From the start | Off | 85. On (35): work then waits for a person who asked for no guard |

## Changes as people read them

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| How a diff reaches a person | A file, `.furb/git/changes.diff`, that the window reads. Whoever calls `changes()` gets one line with its place, person or agent | 86. In a message (40): the model pays for each line that only a person reads |
| New files | An index of its own, so they show and nothing of his index changes | 90. `git add -N` in his (20): it changes what he staged |
| What he writes at lines | One message with all of it, when he sends it | 84. One message for each (55): each wakes the model |
| What a commit takes | The paths that the agent names, else all that changed | 85. Always all (30): several work in one folder |
| A pull request | The program `gh` | 80. The API of GitHub (55): a key and code of our own |
| The threads of its review | A file, `.furb/git/threads.jsonl`, that `threads()` writes and the window draws at the lines. GitHub holds the truth | 86. A copy that both sides change (35): two truths to settle |
| How an agent hears of a new word there | `threads(wait=True)`, one command that ends when a person said something new | 88. The agent looks again and again (40): a reply for each look |
| Who speaks on GitHub | 🤖 stands before what an agent wrote, and nothing before what a person wrote in the window | 85. All in the name of the account (30): nobody sees who spoke, and an agent wakes on its own words |
| A comment that GitHub refuses | It stays in the window, with the reason | 90. Lost with a notice (10) |
| What each agent reads of it at its start | One line that names its functions | 88. The functions whole (40): hundreds of tokens in each start, for what few sessions use |

## Learnings, a step back and a ceiling

- **Learnings before a compaction**: the kit `learn` asks an agent what its past taught, while it is whole, through the event `compact` of the kit `compact` (88). In the question of `compact` itself (55), it would pay each agent for it and know the texts of a project. After the compaction (10), the past is gone. It is off by default, since not each agent has something to teach.
- **A step back in the middle of work**: `learn` also asks after each 15 minutes of work which step cost the most, and wants a change and no report. Work that ends brings the question (90), so an agent at rest or a night that was off costs nothing. A timer (45) asks who does nothing, and keeps furb from ending a program that nothing can wake. A line in the text of each agent (25) is paid by all and forgotten in long work. A count of replies alone (60) knows no minutes. It counts from the end of the last question, so its own work brings no next one. Five replies must stand between two, and since a person spoke while the agent works. A copy begins its own count. One long program that waits brings no question, which is for `patience`.
- **A ceiling and a hold**: the kit `ceiling` asks a person with a call that comes first, so no model is asked and each window shows who can act (90). A state `paused` in the engine (45) is a second way to stand still, with a silence of its own. A model that is told its budget (30) can pass it.
