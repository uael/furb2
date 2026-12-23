---
name: design-people
description: Use before you change or judge the socket and its lines, who may do what, an invitation, a login, who is here, a message between people, or a command that a person types and an agent calls.
---
# Decisions: people, the socket and what each can do

What a line may hold stands at the head of `crates/furb-protocol/src/lib.rs`. How a decision is taken stands in `design`.

## The room

Each message says who said it, to whom it goes, and what it is about: a call, a place in a file, or nothing. The daemon writes the
author from the connection. The sender names the reader, so people can talk without waking a model, and an agent hears that talk later as
one block. [Pi Roam](https://github.com/earendil-works/pi/tree/main/apps/roam) is the nearest to it, a session that several people share: read its
`docs/ui-extension-points.md` before you say that furb gives as much. A thread would be a kit that groups messages by what they are about, and none is built (89 for the room, 38 for threads in the core).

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
- What a person types after a name reaches the argument that it means. Each argument takes one word while another must follow, and so does a name or a number before a text. Else it takes all that is left. The signature says so, with an argument called `id`, `to`, `name`, `key` or `label` as a name, 86. A mark in each signature (70): a kit that forgets it loses words and says nothing. Only the arguments that must be there (0): `/drop wish3 not blue` lost the reason. `LINES` of `check/commands.py` and of each kit holds what a line means, and a function with several words and no line fails.
- The rights of a person hold for a command as for a message.

The check takes each function that an agent can call, runs it once as a function and once as a command, and compares the events. A function
with no first line fails, since a person could not be offered it. A word with no type takes the type of its default, else a text.

- An unknown command is refused at the socket with the nearest names, so no log holds it and no model reads it.
- A function of a kit whose name begins with `_`, and a hook, is no action.
- A word that no text can be, such as the show of `read`, can be given through `/run` alone. The check lists each one.

## People

| Decision | Weight | Why, and what lost |
|---|---|---|
| **The rights and the presence of people stand in `people.json` beside the agents** | 90 | They act with no sandbox and no model, for each line of each client, and each agent has a log of its own that knows no other. A log of the people (45) is a second reader and writer of rows for ten names. The log of `main` (45) mixes what no agent hears into what one heard. A state of an agent (20) waits for its step |
| **Each window reaches its session through `furb socket`, at home and by ssh** | 88 | One way to a session, so the start of a daemon, a login and a lost link are written once. A socket at home beside ssh (55) is two ways that differ |
| **ssh lets a person in, and his key runs `furb socket <name>` alone** | 92 | The line in `authorized_keys` has `restrict,command=`, so the machine proves who he is and furb holds no secret. A login of furb (30) and a port of furb (25) are one more thing to keep safe |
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

## Whom a message reaches

The daemon alone decides it, where each line of a person comes in (90). Before, the window read a name in front by itself and no other door did, so `furb say "@kits words"` went to main and nobody heard of it. A second reading in `furb say` (45) leaves out each client to come.

| A message begins with | It goes | Weight, and the strongest other |
|---|---|---|
| The name of an agent that lives | To him, without the name, wherever the person stands | 90. Only when the line names no agent (74): the window then needs a rule of its own |
| The name of an agent and of a person | To the agent | 78. To the person (50): the words wake nobody |
| The name of an agent that ended | Nowhere: it is refused with the reason, and the words stay in the input | 85. Whole to main (40): who wrote them believes that the other one read them |
| Two readers, as `@kits @window` | Nowhere: it is refused | 80. To both (45): one key and two receipts. To the first (40): the second never hears of it |
| A file, a word such as `@media`, or a name that nobody has | Whole to where he stands, and the receipt says where | 88. Refused (30): people write such words |

- What an agent says by `say(text, to)` is never looked at: he names his reader.
- A line that comes again is first looked for by its key in each log, and only then by its name (95). An agent that began or ended between would else give it a second reader. A deleted agent took his log along, so such a line counts as new.
- `furb say` and `furb ask` tell on stderr where words went that begin with `@`.

A right to speak is worth the account of the owner, since an agent does what it is asked with his files and commands. The invitation says so.

## What proved false

Each was believed, and a run or a question showed it false.

- **Who may only speak runs no code.** The first programs of an ask and a type that calls something ran with no model between. Both need the right to command now, and `check/breaks.py rights` holds it.
- **One more word at the end of an event hurts nobody.** An agent keeps the engine of the build that began it until it changes, and that engine passed over an ask with a sixth word, so nobody was ever answered. `check/breaks.py build` holds it.
- **A key of a client is enough.** Two people could use the same one, and one key answered two questions. The log now holds it with the name of the person, and the same key with other words is refused.
