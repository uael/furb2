# team: several experts in one worktree

`agent.py` holds the verbs, `team.py` what all agents of a repository share in the folder `team` of git, `skills/team` how experts work, and `skills/dx` the craft of who owns the tools. `python3 -B kits/team/try.py` plays turns, bounds and what is told with real processes.

What a tool can hold is no rule in the skill: a turn for heavy work, the time of an edit, a landing of one's own paths alone, a step that many meet, who is told of lost time.

## Decisions

The number behind each is its weight.

- **Who owns what** stands in the settings of the project, 88: each agent reads the same table. In a skill 60: `expert()` could not read it.
- **An edit in the part of another** is allowed, and its expert is asked first, 84. A write that is refused until he lends the file 40: each change over two parts then waits for a reply.
- **Two who change one file**: the second reads it with his next turn, and whose edit a landing took hears of it, 86. A landing that is refused while somebody else has an edit there 50: a file that all write then lands for nobody. Only what `write()` wrote has a name, so a file that a command changed says nothing.
- **A step that many meet**: `alone()` asks those with an open edit and the experts who work there, then pauses, runs and wakes, 88. A line in the skill alone 45: who does it by hand forgets one, or a failure leaves one asleep. Wait for a moment with no open edit 10: with fifteen agents it never came. Who does not answer in ten minutes goes along, 84, since one long reply would hold up all. One who says no stops it, 82: he knows what the caller does not. The pause has a time of its own, so a kill of the caller leaves nobody asleep. `wake()` ends the pause of anybody, so one who looks paused already is left alone.
- **An expert** begins the first time that somebody needs him, 90, and lives as long as his part, 86. All at the start 35: each reads 35,000 to 55,000 tokens before he has work. For each task anew 30: what he learned is gone.
- **An expert with a new name**: `was` beside his name, and the first agent renames the one that lives, 88, since one that rests hears of no setting. What the program keeps stands under the old name, and `names.json` leads to the new one, 86.
- **A text with a fault** wakes the expert of its path with all of it, and a person reads one line with his name, 88. The first agent for each 40: it passes on what it cannot judge.
- **Who does the work of a part**: its expert himself, 90. A copy or an agent for each piece 40: what each learns ends with it.
- **Who thinks along from outside**: a model of another maker, before a hard choice is built and as a judge, 86, never as an expert that builds, 15. Who asks takes its name from `models()`: a rule in `consult()` hides who judged.
- **Who decides**: those whose parts it touches and who asks, 88. The mean decides when it leads by 10, else the highest of the lowest weights. 0 forbids. Who does not answer in ten minutes is left out, and the result says so. One who leads 20: all wait for him.
- **How a change lands**: by the command of the project, 90. A landing of this kit's own that proves many in one run 50: it held, and a landing took 4 % of a day. Take it up when `pace()` says that landings wait for each other.
- **Heavy commands** get a place by the setting `heavy`, 87. A program that each agent must put before it 50: some did not. The kit starts another command in the place of the first, so `window.py` hides that one. The words of the wait fit in 48 columns, else the row says `1 line`.
- **The order of the places**: a command of two minutes at most goes before a longer one that came up to five minutes before it, 86. Before each longer one 60: four long ones stood for 10 to 22 minutes. A place for short ones alone 20: two hours played again waited 2 to 4 times as long. Each place that an agent holds puts his next command five minutes later, 88: who cut one proof into 16 parts held three of four places.
- **How many places**: `places`, and twice as many while a quarter of the processor is free, 86. One stays one. While macOS is short of memory they go one at a time, and none begins while it is critical.
- **Who waits gives his place back**, 88, and runs on: in ten looks over 20 s fewer than half found a process of his that ran or waited for the processor or the disk. The seconds that it used 40: on a full machine one that computes gets few, so all would let go and more would begin. A pattern for such commands 20: no words tell which one waits. He that computes again takes a place when one is free, 80. What a daemon does counts, by a mark among the names that it was given.
- **A command is over once it ended**, 90, also when what it left behind holds its output open. To wait for the end of that output 0: one held a place for an hour with nothing to do.
- **What a command that waited says**: a last line `[it waited 67 s for a place]`, which who reads the last line takes away. One that its limit ended raises with the words of the core, and never as a failure with 124.
- **One who owns the tools**, `tools = true`, 86, is told once a cause took 15 minutes in sum and each time that it doubled. One who holds what people want assigns and approves nothing, 80. No more such roles, 85.
- **What is new and slows all**, 86: a cause that cost 15 minutes in the last hour and three times as much as in an hour of the day before. Who owns the tools is asked for what brought it and what is done, and a person reads both in one line, once a day for each cause. The sum alone, as for the owner 45: it tells of what was always so. Without three hours to compare with nothing is told.
- **An expert who ends nothing for an hour** is asked by the kit itself for the cause and changes it before he goes on, 87. A person reads both at once, and after an hour of work, or at rest, how much he ended since. A line in the skill 40: who is stuck does not look at the clock. The owner of the tools looks at each 45: he does not know the work. What ends is a landing or an answer to somebody else, and what he asked himself is none. Only work counts: rest, and a reply that waited past ten minutes for a limit or a pause, are taken out. `learn` asks at that time what cost the most, and one of the two waits for the other.
- **The numbers** come by themselves, 90, and only what no tool sees by `report_delay()`. Minutes stand beside the share of landings that repair, 88: alone they reward poor work.

## What was measured

On 23 December 2026, with Sonnet at medium effort and one or two runs each: eight wishes took one agent 8.4 min and $0.93, three experts in one tree 2.8 min and $1.04, and with a worktree for each 11.2 min and $2.11. Fourteen wishes: 12.0 min and $1.58, against 4.5 min and $1.88 with six experts. The first build of a new target took 218 s, one more in a shared one 1 to 4 s. Not measured: a whole day, and two experts who change one crate at once.
