# The kit memory: the agent files of each folder

A number behind a way is its weight, and the skill `design` says how one is taken back.

- Each path that the kit asks for counts from the folder of the session. `me.cwd` moves, and the files of the first folder would then be looked for below the second.
- `stays` holds only what outlives a compaction. A file of a folder where the agent only looked stands in its turns and not there, so ask `_holds(path)` whether it reads one.
- `tree()` in `check.py` gives an agent in a folder with files, and `w.did` the calls that ended.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| Which files | AGENTS.md, CLAUDE.md, AGENTS.local.md and CLAUDE.local.md of each folder, with what they import as `@path`, one text once | 85. CLAUDE.md only where no AGENTS.md is (60): in three real repositories both stand, and each says something of its own |
| When they come | At the first step there, before the next reply: a read, a write, or a command that names the folder by a path, by `cd` or `-C`, or as a package. A program that a command runs by its path is no step in its folder, and what is named behind it is | 90. Read and write alone (40): most work goes through commands. A run too (55): each agent that ran one check read how checks are written, 2,900 tokens until its next compaction |
| A file that speaks to somebody else | The setting `without` names it by its path or the end of it, such as the notes of a person for another harness. No agent reads it, nor what it alone names, and who held it reads that it holds no more | 88. A CLAUDE.md that takes in the AGENTS.md beside it speaks to Claude Code alone, with no setting (60): that is so in two of three real ones, and the third holds rules for all. To move such notes (40): the other harness finds them by that name |
| A copy of the project for a try | Below `tmp` of the agent a file that ends with the path of one that it holds, and has the same first line, is not told | 85. Tell each (20): one agent held three AGENTS.md twice, and each merge into its copy told their changes, some 30,000 tokens in an hour. Tell none below `tmp` (45): a clone of another project has rules of its own |
| A write before any of it was read | It is refused once with the names of the files, and the agent reads them in that turn. A write of a person, and one where nothing binds, goes out at once | 80. Tell them after the write (62): the first decision in a folder is made without its rules. An index of all folders at the start (55): tokens for folders where nobody goes |
| After a compaction | Those of the working folder, of those above and of the person stay. Of the others only the folders where the agent wrote since the compaction before. A folder where it only looked is let go, and its next step there brings it back | 90. Each folder ever seen (20): ten crates that were looked at cost ten files in each reply |
| Who owns a folder | An agent whose `me.cwd` it is, as `first_programs=["me.cwd = 'crates/furb-log'", "await skill('rust')"]` says. It has the files from its start and over each compaction | 86. A list of owners in a setting (45): one more truth |
| A file that changes, comes or goes | It is told at the next message, and within a minute of work without one | 85. Only at a message (55): an owner works for hours without one |
| Two that write one file | `write()` carries the text that it was made from, so the second is refused and reads again. A command such as `sed -i` has no such guard | 90 |
| The ledger of a folder | Its AGENTS.local.md, which its owner alone writes and git ignores by `*.local.md` in the `.gitignore` of the repository | 85. One file for all (50): each owner reads the work of all others |
