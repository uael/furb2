# team: several experts in one worktree

`agent.py` holds the verbs, `team.py` what all agents of a repository share in the folder `team` of git, `skills/team` how experts work, and `skills/dx` the craft of who owns the tools. `python3 -B kits/team/try.py` plays turns, bounds and what is told with real processes. What a tool can hold is no rule in the skill.

## Decisions

The number behind each is its weight.

- **Who owns what** stands in the settings of the project, 88. In a skill 60: `expert()` could not read it.
- **An edit in the part of another** is allowed, and its expert is asked first, 84. A write that is refused until he lends the file 40: each change over two parts then waits for a reply.
- **Two who change one file**: the second reads it with his next turn, and whose edit a landing took hears of it, 86. A landing that is refused meanwhile 50: a file that all write lands for nobody. Only what `write()` wrote has a name.
- **A step that many meet**: `alone()` asks those with an open edit and the experts who work there, then pauses, runs and wakes, 88. Wait for a moment with no open edit 10: with fifteen agents it never came. Who does not answer in ten minutes goes along, 84, and one who says no stops it, 82. The pause has a time of its own, so a kill of the caller leaves nobody asleep, and one who was paused already is left alone.
- **An expert** begins the first time that somebody needs him, 90, lives as long as his part, 86, and does its work himself, 90. All at the start 35: each reads 35,000 to 55,000 tokens before he has work. For each task anew 30, or a copy for each piece 40: what it learned is gone.
- **An expert with a new name**: `was` beside his name, and the first agent renames the one that lives, 88, since one that rests hears of no setting. `names.json` leads from the old name to the new one, 86.
- **A text with a fault** wakes the expert of its path with all of it, and a person reads one line with his name, 88. The first agent for each 40: it passes on what it cannot judge.
- **A model of another maker** thinks along before a hard choice and judges, 86, and never builds, 15. Who asks takes its name from `models()`.
- **Who decides**: those whose parts it touches and who asks, 88. The mean decides when it leads by 10, else the highest of the lowest weights. 0 forbids. Who does not answer in ten minutes is left out. One who leads 20: all wait for him.
- **What they read of a decision**: what was taken, the first line of the question, each weight with its reason, 88. The whole question again 30: 1,900 of 4,500 tokens for each of nine agents who had just weighed it. Who asked reads it once, as the result.
- **How a change lands**: by the command of the project, 90. One of this kit that proves many in one run 50: take it up when `pace()` says that landings wait for each other.
- **Heavy commands** get a place by the setting `heavy`, 87. A program that each agent must put before it 50: some did not. The kit starts another command in the place of the first, which `window.py` hides. The words of the wait fit in 48 columns.
- **The order of the places**: a command of two minutes at most goes before a longer one that came up to five minutes before it, 86. Before each longer one 60: four long ones stood for 10 to 22 minutes. A place for short ones alone 20: they waited 2 to 4 times as long. Each place that an agent holds puts his next command five minutes later, 88.
- **How many places**: `places`, and twice as many while a quarter of the processor is free, 86. While macOS says that memory is short, three as long as a quarter of it is free, else one, and none begins while it is critical. One alone whenever macOS says so 30: the wait went from 24 s to 865 s with half of the memory free.
- **What who waits reads**: how many places there are and who holds them, 86. `other heavy commands run` 20: for two hours nobody saw that a session had 2. It looks once in two seconds, since five looks each second load what it waits for.
- **Who waits gives his place back**, 88, and runs on: in ten looks over 20 s fewer than half found a process of his that ran or waited for the processor or the disk. By the seconds that it used 40: on a full machine all would let go and more would begin. When he computes again he takes a place that is free, 80. What a daemon does counts, by a mark among the names that it was given.
- **Another machine**: a heavy command that `elsewhere_for` names goes to the program of `elsewhere` before it waits here, 90, holds no place and counts in no wait. A choice of the agent 40: it knows neither the load nor what has to stay. One that broke on the way does not run again, 88, since nobody knows what it did there. `{seconds}` hands the limit over, since that program alone knows when a wait over there is over, 86. A build whose result is used here stays here.
- **A command is over once it ended**, 90, also when what it left behind holds its output open.
- **What a command that waited says**: a last line `[it waited 67 s for a place]`. One that its limit ended says so in the words of the core before it, with 124.
- **One who owns the tools**, `tools = true`, 86, is told once a cause took 15 minutes in sum and each time that it doubled. No more such roles, 85.
- **What is new and slows all**, 86: a cause that cost 15 minutes in the last hour and three times as much as in an hour of the day before. A person reads what brought it and what is done in one line, once a day for each cause.
- **An expert who ends nothing for an hour** is asked by the kit for the cause and changes it first, 87. A person reads the cause and the change. How many things he ended after it he reads alone, 88: in the room 15, where nobody knew which change and which things were meant. A line in the skill 40: who is stuck does not look at the clock. What ends is a landing or an answer to somebody else. Only work counts, and no wait for a limit. `learn` asks at that time too, and one of the two waits for the other.
- **An expert with nothing left** runs the command `next` for his paths after five minutes and asks himself with the lines that are new, 90. Lines that he answered wake him no more, he looks again each half hour, and of two agents of a part the first alone does. A coordinator with a timer 20: one agent then holds up all.
- **The numbers** come by themselves, 90, and only what no tool sees by `report_delay()`. Minutes stand beside the share of landings that repair, 88: alone they reward poor work.

When many wait and places stand empty, read the number behind `heavy <limit>` in `ps`: `/config kits.team.places` names the file that gave it. The other cause is a full processor, `top -l 2 -n 0`.

Measured on 23 December 2026 with Sonnet at medium effort, one or two runs each: eight wishes took one agent 8.4 min and $0.93, three experts in one tree 2.8 min and $1.04, and with a worktree for each 11.2 min and $2.11. Fourteen wishes: 12.0 min and $1.58, against 4.5 min and $1.88 with six experts. Not measured: a whole day, and two experts who change one crate at once.
