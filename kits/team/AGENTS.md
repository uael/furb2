# team: several experts in one worktree

`agent.py` holds the verbs, `team.py` what all agents of a repository share in the folder `team` of git, `skills/team` how experts work, and `skills/dx` the craft of who owns the tools. `python3 -B kits/team/try.py` plays turns, bounds and what is told with real processes.

What a tool can hold is no rule in the skill: a turn for heavy work, the time of an edit, a landing of one's own paths alone, who is told of lost time.

## Decisions

Each option has its weight from 0 to 100. Change one only with a new fact.

- **Where who owns what stands.** In the settings of the project, 88: each agent reads the same table, `furb config` shows it, and a stranger's project has its own. In a skill 60: `expert()` could not read it. In the names of the agents alone 55: nobody knows the owner of a part before he lives.
- **An edit in the part of another.** It is allowed, and its expert is asked first, 84. A write that is refused until he lends the file 40: each change over two parts then waits for a reply, and no loss of the day that taught this came from such an edit. `write()` already refuses a text that is older than the file.
- **When an expert begins.** The first time that somebody needs him, 90. All at the start 35: each reads 35,000 to 55,000 tokens before he has work.
- **How long he lives.** As long as his part, 86, so `_stays` sets `me.kept`, by which kits/agents leaves him on the list. For each task anew 30: what he read is paid again, and what he learned is gone.
- **Who does the work of a part.** Its expert himself, 90. A copy of him for each item 40: what each learns ends with it, and he judges what he did not do. An agent for each piece 10: on the day that taught this three experts had begun 62 of 74 agents, and the person could not see who worked.
- **Who thinks along from outside.** A model of another maker, before a hard choice is built and as a judge, 86. Only as a judge afterwards 60: the dearest mistakes stand in the design by then. A fresh agent of the same model 55: it can share the blind spots of who did it. As an expert that builds 15: a part then has two hands. Who asks takes its name from `models()`, 80. A rule in `consult()` that picks one 60: it needs a table of makers that nobody keeps, since one kit serves many, and it hides who judged.
- **Who decides.** Those whose parts it touches and who asks, each with a weight for each option, 88. The mean decides when it leads by 10, else the option whose lowest weight is highest. 0 forbids, since one side can know that a way cannot work. One who leads 20: he waits for nobody, and all wait for him. A second round when it is close 45: it costs each side a reply more, and the first round already holds the reasons.
- **Who does not answer.** After ten minutes it is decided without him, and the result says so, 85.
- **How a change lands.** By the command of the project, 90, or by a commit of its paths. A landing of this kit's own, which commits first and proves all that came since in one run, was built and tried with eight at once, 50: it held, but a landing took 4 % of the time of a day, and a second way to land costs more than that. Take it up again when `pace()` says that landings wait for each other.
- **Heavy commands.** The kit gives each one a place by the setting `heavy`, 87. A program that each agent must remember to put before it 50: some did not. A bound on the number of agents 20: most of them wait for no processor.
- **What a person sees of a wait.** His command once, and `waits for a place` with its seconds in the row of it, 88. The kit starts another command in the place of the first, so `window.py` hides that one and gives the new one its words, as `kits/guard` does. A state of a call in the core 40: the core then knows of places. The words fit in 48 columns, since the window gives a longer line as `1 line`.
- **The order of the places.** A command that takes two minutes at most goes first, then who came first, 82. One place for these alone 20: two hours of real commands played again waited 2 to 4 times as long with it, since it stands idle while long ones wait. By what each took before 60: 5 to 15 % less, for 20 lines. While macOS is short of memory they go one at a time, and none begins while it is critical, since two large ones took a machine down. None while it is short 40: that can last for hours.
- **What a heavy command that waited says.** Its output ends with a line `[it waited 67 s for a place]`. A program that reads an empty output or the last line takes that line away first. One that its limit ended raises with the words of the core, `it ran longer than its limit`, and never as a command that failed with 124: a proof that lasts was taken for one that failed.
- **How many places.** `places` of them, and twice as many while a quarter of the processor is free, 86. One place stays one, since who sets that wants no two at once. A fixed number alone 45: with four places on 14 cores and ten commands that waited, four tenths of the waiting fell on moments with four cores free or more. By the load 10: at a load of 60 half of the cores were free. By the memory that is free 30: macOS says itself when it is short, and then they go one at a time.
- **One who owns the tools.** An expert like the others, with `tools = true`, 86. Nobody 30: on the day that taught this the waits, false faults and stopped landings were on everybody's way and on nobody's list. One who also gives the work 0: that is a leader. He is told once a cause took 15 minutes in sum and again each time that it has doubled (each 15 minutes more 30: nine words on one cause in an hour, each a reply of his), and only while he lives, so no word goes out for each loss.
- **One who holds what people want.** An expert like the others, whose part is where the wishes and stories stand, 80. He says what, why and what comes first, and assigns, approves and relays nothing.
- **More such roles.** None, 85. One who judges quality all the time 60: a fresh agent for each judgment has no past that bends it. One who guards what a person feels 45: what failed there was an expert who had lost his skills.
- **How the numbers come.** By themselves, from the first edit, the landing, the waits and the heavy commands, 90. A report that agents write 25: it costs replies and says what they believe. Only what a tool cannot see is told by hand, `slow()`.
- **What the numbers reward.** Minutes beside the share of landings that repair what landed in the three days before, 88. Minutes alone 20: they reward fast and poor work. Tokens as an aim 10: `cost()` tells them, and none of them is saved where quality is decided.

## What was measured

23 December 2026, Sonnet at medium effort, on a Mac at a load of 20 to 40. Eight real wishes on two kits and the window, one of them across two kits and one a decision among four, then six more on six other kits. Cases that no agent saw judged thirteen of the fourteen, and all held in each run. One run each, the team twice.

| Who, for eight wishes | The last one stood after | Whole run | Cost |
|---|---|---|---|
| one agent, all given at once | 8.4 min | 9.1 min | $0.93 |
| one agent, one given after the other | 8.1 min | 8.2 min | $0.89 |
| three experts and who asked, one tree | 2.9 and 2.7 min | 3.9 and 3.3 min | $0.98 and $1.10 |
| the same, a worktree for each | 11.2 min, with 5 merges and one repair | 12.8 min | $2.11 |
| the same in one tree, with one who owns the tools | 5.8 min | 8.3 min | $1.53 |
| the same without him, on the tool that he had repaired | 6.7 min | 7.8 min | $0.97 |
| the same in one tree, with one who holds the product | 3.7 min | 6.9 min | $2.39 |

| Who, for fourteen wishes | The last one stood after | Whole run | Cost |
|---|---|---|---|
| one agent | 12.0 min | 13.1 min | $1.58 |
| six experts and who asked, one tree | 4.5 min | 5.6 min | $1.88 |

- Who owned the tools brought nothing to the wishes of that run. He took 14 false faults out of the check that all of them used, and that pays only later. The spread between equal runs is as large as his effect, so one run does not show it.
- One tree keeps a build cheap: three owners who changed three crates at once in one target waited 1 to 4 s each, and the first build of a new target took 218 s. A half-written crate stops only those that stand on it.
- Not measured: a whole day, more than seven agents, two experts who change one crate at once.
