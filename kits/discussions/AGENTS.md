# discussions: what is said at a place stays there

A word with `about` of a file, a line or a call is kept in `.furb/discussions/discussions.jsonl` of the folder of the session, and each window and each agent reads it from there.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| Whose it is | A kit of its own | 86. A part of `kits/git` (55): a discussion needs no diff, no commit and no repository, and the notes on a diff are one message that ends once it was sent |
| Its name | `discussions` | 86. `talks` (60): the window says `talk` of each message, so the word names two things. `threads` (40): those of a pull request have it |
| Where it stands | A file that is only added to, one write for each row | 88. In the memory of an agent (45): another agent and a person with no agent read nothing. In the log (30): the core then knows of places |
| What names a line | Its number and its text. It stands now at the equal line that is nearest to where it stood last, and says so when no line is equal | 87. The number alone (20): the first line that is added above moves each discussion to a wrong one. A mark in the file (10): it changes the code |
| Who joins which | A person joins the one at the place as it is now. An agent also the one that had this number before | 84. One rule for both (60): the change of the agent itself moved the line, and its answer then began a second one |
| Who keeps a word of an agent | The agent that spoke | 90. Each agent that heard it (0): it stands there twice |
| What an agent reads | What was said at a place before, once, with the word that brings it there | 85. All that is open at each start (30): it is paid at each reply, and most of it is about other files |
| How it ends | By `done=True`, or by `d` in the window. The rows stay in the file | 82. It ends with an answer (35): who asked has not said that it holds |

`_now` and `_split` of `agent.py` stand in `window.py` a second time, since the window runs in a sandbox of its own. `discussions_hang` in `check.py` plays both on one file that changed.
