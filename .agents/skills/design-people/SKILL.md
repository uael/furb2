---
name: design-people
description: Use before you change or judge the socket and its lines, who may do what, an invitation, a login, who is here, a message between people, or a command that a person types and an agent calls.
---
# Decisions: people, the socket and what each can do

What a line may hold stands at the head of `crates/furb-protocol/src/lib.rs`. How a decision is taken stands in `design`.

## The room

Each message says who said it, to whom it goes, and what it is about: a call, a place in a file, or nothing. The daemon writes the
author from the connection. The sender names the reader, so people can talk without waking a model, and an agent hears that talk later as
one block. For people and agents of several machines, and what Pi Roam and others teach, load `design-rooms`. A thread would be a kit that groups messages by what they are about, and none is built (89 for the room, 38 for threads in the core).

## The socket

One socket. A client asks for the entries of each agent from a row on, and says events. Fields are only added, an unknown one is ignored, and an
unknown request is refused alone by its name. No version ends a connection. The socket carries entries and never a layout.

## One action, two doors

What a person can do, an agent can do, and the other way round. furb-land had verbs for the model, slash commands for the person, keys and
clicks for the window, and each list lacked something of the others.

| Option | Weight | Why |
|---|---|---|
| **An action is one Python function, and a command is another way to call it** | 92 | `reload()` and `/reload` are the same code. The name, the arguments and the help come from its signature and its first line, so no second list exists. |
| Two lists, and a check that compares them | 55 | Each action is written twice, and the check comes after the fault. |
| Commands for people alone | 0 | An agent then lacks a power that a person has. |

- `/stop reply12` calls `stop("reply12")`, and `/fork reader source=me` calls `fork("reader", source="me")`. A word takes the type that the
  signature gives, and the last text takes the rest of the line, so `/bash cargo test` needs no quotes. `/run` takes any Python.
- A command is an event of the log with its author, and the answer goes to him. The model is told in its next turn what he ran, and is not
  woken by it.
- A kit adds an action by defining a function. A key, a button and an entry of a menu name that function too, so the window can do nothing
  that has no name.
- What belongs to furb as a whole, such as `reload`, a model, an account, a setting, a session or an update, is a function as well.
- An agent can open, arrange and change a window as a person can. One thing stays apart: nobody speaks in the name of another, so what an agent
  does is signed by the agent.
- What a command left to run belongs to its person to the end: he is told each end under the name of the command, and it wakes no model, which reads it in its next turn. 93, against the room as its owner (10): each background command of a person then paid for a reply.
- What a person types after a name reaches the argument that it means. Each argument takes one word while another must follow, and so does a name or a number before a text. Else it takes all that is left. The signature says so, with an argument called `id`, `to`, `name`, `key` or `label` as a name, 86. A mark in each signature (70): a kit that forgets it loses words and says nothing. Only the arguments that must be there (0): `/drop_wish wish3 not blue` lost the reason. `LINES` of `xtask/check/commands.py` and of each kit holds what a line means, and a function with several words and no line fails.
- The rights of a person hold for a command as for a message.

The check takes each function that an agent can call, runs it once as a function and once as a command, and compares the events. A function
with no first line fails, since a person could not be offered it. A word with no type takes the type of its default, else a text.

- An unknown command is refused at the socket with the nearest names, so no log holds it and no model reads it.
- A command has one name, with no kit in front of it, and the list behind `/` shows the kit beside it, 88. `/git:commit` finds it too, and is needed only when two kits give one name. The kit as a part of each name (45): ten kits have a verb of their own name, a program of Python takes no colon, and who searches knows the act and not its kit. An older name goes on as a way to the new one and stands in no list (90, against its end at once, 30: what a person has in his fingers and in his scripts then fails).
- A function of a kit whose name begins with `_`, and a hook, is no action.
- A word that no text can be, such as the show of `read`, can be given through `/run` alone. The check lists each one.

## People

| Decision | Weight | Why, and what lost |
|---|---|---|
| **The rights and the presence of people stand in `people.json` beside the agents** | 90 | They act with no sandbox and no model, for each line of each client, and each agent has a log of its own that knows no other. A log of the people (45) is a second reader and writer of rows for ten names. The log of `main` (45) mixes what no agent hears into what one heard. A state of an agent (20) waits for its step |
| **Each window reaches its session through `furb socket`, at home, by ssh and through a program in the folder `ways` of furb** | 88 | One way to a session, so the start of a daemon, a login and a lost link are written once. A socket at home beside ssh (55) is two ways that differ |
| **ssh lets a person in, and his key runs `furb socket <name>` alone** | 80 | The line in `authorized_keys` has `restrict,command=`, so the machine proves who he is and furb holds no secret. A phone has no ssh, so the next row stands beside it. A login of furb (10) and a port of furb (0) are one more thing to keep safe |
| **For a phone and with no ssh a node in the tailnet of the owner lets a person in, and runs the same `furb socket`** | 88 | Tailscale names the login and the device of who comes, and no word of his does. `kits/tailnet/AGENTS.md` has the ways that lost. What a person may do is still asked in one place |
| **Four rights in one order: nothing, read, speak, command** | 86 | Each holds those before it, so a person can say what a guest may do in one word. A right for each call (40) is a table that nobody reads |
| **An agent takes rights and gives none** | 90 | It does what each speaker asks, so a guest would get more than he has by asking for it. Only a command that a person typed gives a right, so the verb of the kit `invite` stands below the line of what a model reads |
| **First programs and a type that calls something need the right to command** | 93 | Both run as they stand, with no model between. To refuse them to everybody (35) takes a power from the owner |
| **A lost right ends at once what rests on it** | 89 | His windows, his commands, his asks and the questions that wait for him. To let them run out (40) leaves a guest at work who is out |
| **`main` reads with its next turn that a right was given, changed or ended, and never who opens or closes a window. None of it wakes a model** | 87 | It speaks to people whose rights decide what it may do for them, and `/allow` goes past its sandbox, so nothing else tells it. To tell each coming and going too (30): each window that opens is a line that changes no step. To tell nothing (45): it goes on with who is out |
| **Who closes his window counts as gone after 10 seconds** | 80 | A link that breaks and comes back says nothing to the room. With no such time (45) each break is two lines |
| **The row of an ask names who asked, and the host writes him into the text that the agent hears** | 88 | An engine of any build takes it, and the model reads no code for it. A sixth word for the engine (0) stopped each agent that an older build began |
| **The kit `invite` writes the key, and the core knows no `authorized_keys`** | 88 | It looks at the key, gives the right by `allow()`, and only then writes the line, so a key never opens before its right stands. The same in Rust (55) was a file of its own for a thing that one kit does |
| **The session itself takes `/allow <name> <may>`** | 90 | It acts also while an agent computes for a minute. Through the sandbox of an agent (40) a lost right waits for the end of its step |
| **A key of somebody who is out stays until the next invitation** | 82 | It opens nothing, since `furb socket` asks `people.json` each time. To take it out at once (60) lets the daemon write in `~/.ssh` |
| **Each window keeps what it sent in a file of its own, and takes over that of a window which closed** | 88 | One file for each person (40): two windows of one person write over each other, and after a restart the host refuses what he did send. The files of closed windows go to the widgets, which merge them, and they are cleared only once that step held: a kill leaves an event twice, and its key makes it count once |
| **The daemon ends a window that says nothing for 35 seconds** | 85 | A machine that sleeps closes no link, so the others would read that its person is here. The keepalive of ssh (50) is a setting of the machine of the owner |
| **An answer stands in the turn of the agent under the name of who gave it** | 88 | Several people can answer the same question, and what a person said stays through a compaction. His name in the value (30) changes the type. A note with his name alone (70) loses his words at the next compaction |

## An agent that speaks to another session

An agent reaches one of another session by its name there, as `ask(str, "..", "kits@shop")` or `talk("kits@shop", ..)`, or by `furb --in NAME ask` in a command, and both sessions belong to one person. The one that hears it has to read who spoke.

| Question | Taken | Weight, and the strongest other |
|---|---|---|
| How the session knows that an agent speaks | Each command of an agent has `FURB_BY`, as `main@7f49a9f82298`, and `furb` says it as `by` beside the line | 88. The words of the person (0): the other agent took them for his, and `furb say /allow` gave a right that no agent may give. The process above the client (40): each system tells it in another way, and a command can outlive it |
| What right such a line has | It is taken only from one who may command, and then counts as that of an agent: it gives no right, clears no `main`, says no yes to what a folder brings, and answers no question to people | 90. The right that the name has (0): each name without `@` in front may command, so a guest would by saying `by` |
| Whether this is a border | No. An agent that takes the variable away speaks as the person, since it runs with his account. It keeps honest work signed | 85. A secret for each agent (30): the same account reads it |
| Where the answer goes | To `furb ask`, which waits. What it asks goes to the people of its session | 86. A line back into the other session (55): it is asked while it waits for this very answer |
| Where the words go that an agent says to the name of one in another session, as `main@7f49a9f82298` | There, by a `furb --in` that the kit agents starts at each say(). It is told when they do not arrive. They stand in its own log too, and a `furb ask` that waits prints them | 90. In its own log alone (0): nobody waited any more, so six messages were lost with no word. Refused with the way that works (60): each asker is shown by that name, and the instructions say to speak to who asked |
| How a question or a `talk` gets there | The daemon of the asker starts `furb socket`, says the line with a key of its own session, and waits for the last line. A cut link is made again, and the key lets the line count once. A stop says the question again, reads its row and stops it there | 88. A job of `furb ask` (40): its stop reaches nobody, so the other one worked on for nobody. A client in a thread (30): it reads each row of all agents there for hours. A second socket between daemons (35): one more door with rights of its own |
| A `by` whose session does not stand in this home | It means nothing, so a check that an agent starts in a home of its own plays a person | 85. To take each variable away in each check (50): the next one forgets it |

## Whom a message reaches

The daemon alone decides it, where each line of a person comes in (90). Before, the window read a name in front by itself and no other door did, so `furb say "@kits words"` went to main and nobody heard of it. A second reading in `furb say` (45) leaves out each client to come.

| A message begins with | It goes | Weight, and the strongest other |
|---|---|---|
| The name of an agent that lives | To him, without the name, wherever the person stands | 90. Only when the line names no agent (74): the window then needs a rule of its own |
| The name of an agent and of a person | To the agent | 78. To the person (50): the words wake nobody |
| The name of an agent that ended | Nowhere: it is refused with the reason, and the words stay in the input | 85. Whole to main (40): who wrote them believes that the other one read them |
| No name | To the agent that this person chose last, by `choose`, as long as it lives, and else to the first one. `people.json` keeps the choice, for each person his own | 90. The client keeps it and sends it with each word (60): two windows of one person then differ, and an older client sends none. The agent that began last (25): his words follow whoever was begun, and he did not say so |
| Two readers, as `@kits @window` | Nowhere: it is refused | 80. To both (45): one key and two receipts. To the first (40): the second never hears of it |
| A file, a word such as `@media`, or a name that nobody has | Whole to where he stands, and the receipt says where | 88. Refused (30): people write such words |

- What an agent says by `say(text, to)` is never looked at: he names his reader, and one that nobody has is told to him.
- A word that names nobody and comes again, as after a cut, goes where it went at first (95): its key is looked for in the logs of the agents that he chose and of the first one before his choice is read. By the choice alone (0) one word stood in two logs, as soon as he chose another agent between.
- A line that comes again is first looked for by its key in each log, and only then by its name (95). An agent that began or ended between would else give it a second reader. A deleted agent took his log along, so such a line counts as new.
- `furb say` and `furb ask` tell on stderr where words went that begin with `@`.

A right to speak is worth the account of the owner, since an agent does what it is asked with his files and commands. The invitation says so.

## The list of all sessions

What is asked and what comes back, field by field and act by act, stands in `crates/furb/AGENTS.md`.

| Question | Taken | Weight, and the strongest other |
|---|---|---|
| Where the state comes from | The logs, read only: 321 agents took 0.09 to 0.18 s. For one whose `lock` is held a question for `people` beside it says whether it answers | 90. The look `agents` at each socket (45): it took 1.5 to 4.5 s in a session of 321 agents, and held its loop as long. A file with the state that each daemon writes (60): a second truth, which an older build does not write and a kill leaves wrong |
| Who answers a window | `furb sessions --json`, which the window runs beside it, and a kit by its `look.py` | 92. A look of the socket (76): the reading and each act then stand in the daemon and in the command line, an older daemon knows neither, and a session that hangs answers for none |
| Where the name of a session stands | Two files in its folder, `named.person` and `named.model`: one name to a line, that of now last, and those of a person go first. A new name is one line written behind the others | 92. One file of fields, `label.json`, written whole under a lock (45): eight renames at once needed the lock, its wait and its fault, and who gave a name was a field that each writer had to keep. In the log (40): a session at rest would need a daemon to be renamed. One file for all sessions (55): it names what is gone, and does not go to the trash along |
| What it means to put a session away | A file `archived` in its folder, which the list reads and the next word of a person or the next first opening of a window takes away. Its work goes on | 88. To end it first (45): who tidies his list loses work that still runs |
| Who makes a name | The kit `projects` asks a cheap model beside the reply to his first words that name some work, by an agent of its own that ends at once. Until then, with no account and after five tries the name of the folder stands, and the first words stand apart in `first` | 88. The first words as a name (30): the list then held a greeting, a notice of furb and sentences cut in the middle. The agent itself (50): one more rule in the text that each agent reads at each reply |
| How a folder that moved finds its session | Each start notes the number of the folder on the disk, its project and its branch in a file of its session. A start in a folder with no session looks for one whose folder is gone and had this number | 82. The path alone (30): the session stands under a name that nobody asks for. A file in the folder of the project (45): furb writes nothing there unasked |
| How a second session of a folder is told from a run, whose daemon ends with who began it | Both are `<first>-<name>`, started by the same words, and the one that stays has a file `stays` | 85. A word of its own to `furb serve` (60): each older build that a session goes back to refuses it. A name that says nothing of the folder (45): after a move of the folder two sessions have its mark, and nothing says which is the first |
| What a removed session leaves | Nothing: one rename to the trash of the same disk. When there is none on that disk, it is refused and stands as it was | 92. Copy and delete (35): a kill leaves two halves |
| Whether an open window brings back what was ended | No. A link that was there once and finds the mark `ended` in its folder starts no daemon | 90. It starts one as after a crash (0): it does so within 50 ms, so nothing with an open window could be ended or removed |

| What happens | What holds |
|---|---|
| Two windows act at once | Each choice is a file of its own and each name a line of its own, so none takes the place of another. The second removal finds nothing and is done |
| A kill in the middle of a removal | Its work is stopped and its daemon ended, and the folder stands whole or lies whole in the trash. The act said again ends it |
| Somebody opens it while it is removed | The act holds `lock` over the rename. Who waited for that file gets it when it lies in the trash already, so who takes a lock compares its number on the disk with that of its path, and tries anew when they differ |
| A new one begins in the folder of a removed one | Both have the same id, since it comes from the path. A window keeps the number of the folder that it joined first, and another number ends it with the words that its session was removed |
| A worktree or a folder is deleted | `stands` is `gone`, with the project and the branch of its last start |
| `pause` of an ended or silent one | It is refused: its work would go on at the next opening, and he believes that it is paused |
| A daemon hangs | `silent`. `end` still ends it by its process and its jobs by their marks, since neither asks the socket. All sockets are asked at once, so the list takes 2 s at most |
| A daemon of an older build | Its logs and `lock` are the same, so its row is whole. A window of an older build knows no mark `ended` and starts the session again |
| A log that cannot be read | It stands in `wrong` with its reason, and all others in the list |
| A name that two sessions have | Allowed. `furb --in <name>` then names both with their ids, and does nothing |

## What proved false

- **Who may only speak runs no code.** The first programs of an ask and a type that calls something ran with no model between. Both need the right to command now, and `xtask/check/breaks.py rights` holds it.
- **One more word at the end of an event hurts nobody.** An agent keeps the engine of the build that began it until it changes, and that engine passed over an ask with a sixth word, so nobody was ever answered. `xtask/check/breaks.py build` holds it.
- **A key of a client is enough.** Two people could use the same one, and one key answered two questions. The log now holds it with the name of the person, and the same key with other words is refused.
