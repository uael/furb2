# The kit git: changes as people read them

A row stands here when somebody would else choose the other way again.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| How a diff reaches a person | A file, `.furb/git/changes.diff`, that the window reads. Whoever calls `changes()` gets one line with its place | 86. In a message (40): the model pays for each line that only a person reads |
| A diff of more than 1 MB | Each file is there with its first 100 KB, and a row says how many lines of it are not shown | 86. All of it (40): a program gets the two ends of so long an output, so files in the middle were missing from what he commits. Refuse it (30): one lock file then hides the ten lines that he wants to read |
| New files | An index of its own, so nothing that he staged changes | 90. `git add -N` in his (20) |
| All files that changed | A list beside the page from 112 columns on, each with its letter and its lines, the one on which he is lit. `l` finds a file by a part of its name at each width | 86. One file at a time, as other reviews have it (55): he goes through a change in its order, and a list on a narrow window takes the place of the code |
| Two sides | From 120 columns of the page on what was stands beside what is, by itself. `left` and `right` change the side | 84. One column at each width (50): half of a wide window is empty, and a function that was written anew stands as ten red rows over ten green ones. A key for it (45): one more thing to choose |
| Where he writes | The field opens right below the line, and a press on its number opens it at once | 88. A dialog over the page (40): it covers the line that he writes about |
| The pull request | Its number and its checks in the top, its title in the side over the files that changed | 85. The title in the top (50): it pushes the path and the lines out |
| What furb writes beside a file for a moment | Left out by three pathspecs, by the names that `crates/furb-machine` gives | 90. A line in `.gitignore` of the project (10): it is not our file |
| What he says at lines | `a` asks at once, and the answer stands there until `d` settles it, by the kit `discussions`. `enter` is a comment, and all of them go in one message by `s` | 86. Each comment at once (50): a review of ten wakes the model ten times. One key and a choice after it (55): a step more at each word |
| Several lines, a folder, an image | `shift` with an arrow, `f` or a click on the folder in the head of a file, and an image that changed is drawn | 84. A mode that marks (50): one more state to leave |
| Several files | A ring at the head of each, by `space`, by `shift` with an arrow, or by `choose several` of the second button and then a click on each. `a`, `c` and `enter` go to all of them | 84. From one head to another, as with lines (60): the files that he means seldom stand side by side |
| A line that went | A question stands at the line that came in its place and quotes what went | 82. No question there (30): what was taken away is what he asks about most |
| The threads of a review | A file, `.furb/git/threads.jsonl`, that `pr_threads()` writes and the window draws. GitHub holds the truth. What was said on the pull request itself stands there too, and `done=True` hides it as resolved | 86. A copy that both sides change (35): two truths to settle. A view of its own (40) |
| Whose words are an order | Those of the account of `gh`, and those that it marked with 👍: `[do it]` stands beside them. All else says `[no order]`, and the agent tells him of it | 90. A rule in the text of the agent (55): it is far from the words. Leave the others out (30): he wants to hear of them |
| How an agent hears of a new word there | `pr_threads(wait=True)`, one command that ends then | 88. It looks again and again (40): a reply for each look |
| Who speaks on GitHub | 🤖 stands before what an agent wrote | 85. Nothing (30): an agent wakes on its own words |
| How the window knows the branch | `look.py`, which the session runs when the window asks | 86. A command of the agent (45): its log grows by each. The engine (30): the core then knows of git |
| The checks of the pull request | One sign that stands still, and the name of the first that failed. A job that was tried again counts by its last try | 86. A spinner (55): it draws eight times a second for work that is elsewhere. The number of each kind (40): he wants the one that failed |
| Which issues furb takes | Open ones that the account of `gh` wrote, assigned to itself or marked 👍, once a person said `/issues yes` in that folder. One that somebody else changed after that waits. A comment that the page hides is cut | 88. Each issue (0): a stranger then gives orders. By itself in each folder with a remote (15): it writes on GitHub unasked. Assigned to him by somebody else (0): that one gives the order |
| Who looks there | One command that waits until something changed | 90. A timer for each look (45): the log grows by each. A webhook (20): it needs a server that the world reaches |
| The mark | The label `furb`, and one message that furb changes later. The answer is a second one, since a change of a message sends no mail | 88. A comment for each step (30): a mail for each. An assignee (40): furb has no account of its own |
| The mark taken off | The work ends, and the issue begins anew | 84. It is only looked at once the work is over (50): he takes it off because the work goes wrong |
| Who works on an issue | An agent with a worktree and a branch of its own. It merges nothing, and hears what he writes there, also after its answer | 88. All in the folder of the session (25): their changes mix. The first agent (40): nobody is there to talk |
| Who writes the state there | The kit in that agent, by the steps of `progress()` | 86. The agent itself (35): it forgets. The one that waits at GitHub (50): it does not know what another agent asks a person |
| What an agent reads after half an hour away | Before its reply the branch, what is not committed, and each move of HEAD by the reflog | 86. At each turn (30): tokens for what it did itself. `git log --since` (40): it goes by the dates of the commits, so a pull does not show |

- The paths of a diff begin at the top of the repository, and those of a discussion at the folder of the session. `here()` and `there()` in `window.py` alone turn one into the other.
- The window sends nothing at the end of a command, since no key of a person stands there: `/changes` after a commit was refused, and the page said `refreshing` for good. So `commit()` itself writes the changes anew, and the window only reads the file.
- A newer text of the kit ends no program of the one before. So the running tasks and calls tell what runs, as in `_at_work` and `_leaves`, and never a name of the module, which begins empty.
- To look at it with no GitHub, put a stand-in `gh` before the real one on the `PATH` of `xtask/check/eye.py`: `shows_checks` in `check.py` has one for a pull request, `_ISSUES_GH` one for issues. The folder needs an `origin` and a push, since a branch with no upstream asks nobody.
- To play a question to `gh` on real data with no write, set `GH_REPO` to a public repository and put the name of one of its writers in the place of `gh api user`.
