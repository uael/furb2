# The kit guard: a say in what commands do

A person needs a harness that he can trust with his machine and that waits for nobody without need. The kit `guard` holds both, and the core knows nothing of it.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| Where a command is stopped | At the event `call`, in the step that made it, so it never began | 90. A wrapper of `bash()` (48): `call("bash")` and the verbs of other kits pass it. A rule of the core (40): the core then knows of guards |
| What a yes does | Another command begins in its place, and the first ends by what that gives, so the program that waited sees no difference | 84. The core holds the call until the yes (60): one more state of a call, in the log and at each restart |
| What a rule means | Its words anywhere in the command, with `*` for any text. A rule that lets run means the whole command, so nothing rides along | 86. A pattern language (55): a person reads it wrong. A parser of the shell (50): never whole, and it looks safe |
| A program that hides what it does | `writes` names folders, and macOS holds each command to them | 82. A container (45): another machine, with none of his tools. Rules alone (30): they stop a mistake and no more |
| What he keeps from agents | `keeps` names files and folders. `kept.py` asks the disk for the true name of each path before a look or a write goes out, and takes what a pattern found out of its answer. For a command macOS refuses the same expressions | 88. A rule with the path in it (30): `cat .e*` and a link pass. Compare the words of the path (35): `Secret`, a link and `../` pass. No look at all but by a walled `cat` (60): each read is a process, and a Text loses what `write()` needs |
| What passes there | What he hands over himself, by `@` or a command. What git holds of the file, and a process that ran before, such as a server. A look of a kit for itself. When nobody can tell, nothing is opened | 84 |
| Who changes the guard | A person alone, by `/config`. An agent is refused | 92. Each agent (0): it lets itself out. An agent that rewrites the engine in its own memory still gets out: the guard holds mistakes and habits there, and macOS the commands |
| Who waits | Only what an agent commands. What a person commands himself, and what kits do for themselves, runs | 88. All (35): he is asked for his own word |
| From the start | Off | 85. On (35): work then waits for a person who asked for no guard |
| An agent that changes no file | `read_only()` in the agent itself, as `first_programs=["await kit('guard')", "read_only()"]` of who begins it. `write()`, a setting and a command to another agent are refused, whom it begins is held the same, and macOS holds each command to the temporary folder of that agent | 88. A setting for some agents (50): who judges is decided at the moment, by a program. A kit of its own (62): it stops calls at the same place. No `bash()` (10): it could not run the test |
| What it still lets through | What a kit writes in `.furb/` or `$FURB_HOME/`, such as the list of wishes or the threads of a review: furb keeps that for people, and it is no file of the work. A write of the agent itself there is refused, and so is a kit that it makes, since that is code | 88. Nothing (20): a person said that no file may change, and that very rule stood on no list. Each write of a kit (45): `make_kit()` is then a door to code |
| furb inside a sandbox of somebody else | macOS begins none in another one, so no command of such an agent runs, and it reads that in place of a hint to a folder | 90. Run it with no wall (10): nobody knows what the outer one holds |
| What a rule that asks does there | It refuses. A judge that waits for a person holds up who asked him | 80 |
| What it does not hold | The network: `git push` sends, and only a rule stops it. On Linux no wall stands, so each command of such an agent is refused with that reason | Open: `bwrap` for Linux, once a run there can show it |
