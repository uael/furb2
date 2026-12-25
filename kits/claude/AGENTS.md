# The kit claude: the program of Claude answers

What holds for each provider of models stands in the skill `design-providers`.

- **A new process for each ask, which brings the whole past** (88): a kill, another account and a copy of an agent are the same case. One that stays open (62) gives its first word 0.7 s sooner, but it holds a second truth.
- **While a person waits for each answer, one stands ready** (88, against one for every agent at rest, 35, since each holds 100 MB): `claude.py ready` begins it with the past that ends in the last reply, and the next ask gives it the words by a socket. From those words to the request, at a load of 150 on 25 December 2026: with a past of 35 KB 0.9 to 2.1 s, and 0.03 s when it stood ready, with one of 775 KB 2.0 to 5.2 s, and 0.7 to 1.7 s. Its socket is named by a hash of all that it was begun with, so an ask with another past, account or effort begins its own. It is a command and no reply (20): an open reply holds up each hook that waits for the rest of the agent.
- **When requests write their past again**, `xtask/check/cached.py` says how much and why, and `python3 -B wire.py` here shows in 2 s, for nothing, whether the real Claude Code sends two requests of one past alike: put what you suspect into its `history`. A proxy of your own stands as `ANTHROPIC_BASE_URL` after `CLEAN` in `environment()` of a copy, and writes no header, since one holds the token.
- To play a refused ask of a real session again, build its past from the log: each entry of the kind `reply` holds `["reply", ask, model, same, turns]`, and from the first one on `past = past[:same] + turns`. Print counts and places alone, since the words are of a person.
- **Claude takes four marks of the cache, and looks back 20 blocks from each.** Two of Claude Code stand in the system text and one is at the end. The fourth stands where agents that begin alike part (`begins`), and only while nothing of an agent's own past is in the cache. In each ask (0) it met `A maximum of 4 blocks .. Found 5`. What brings the fifth is not found, so an ask that is refused in these words goes out once more without the mark.
- The cache lives 5 minutes [from the start of the request](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) that wrote or read it last. So `Keeps` reads the past again each 250 s while a reply is written (92). By the agent (60) it would come too late, since that hears of a reply only at its end. An agent at rest asks its last ask once more, twice at most (`keep`, 84). An hour for each write (0) costs 2 times the input at each of them.

## Its files and its tries

- The last words of a reply go at `message_delta`, with a line end (90), since furb runs a statement once its line has ended and `done` comes 2 to 5 s later. After its last line the program still holds up its agent, so it tidies little there.
- A limit is told by its words alone, in `CLASSES` (90): a busy host and an account with no money left have the same status, 429.
- **Say which limit stopped an account, and why one is taken again** (90): `at its limit` beside a week that is half used reads as wrong. The window reads the words of `told` by a pattern, and an older text of them stands in the files for days.
- In `limits.json` the time in `until` is at most half an hour on, since a full account is tried again so soon. When it really opens stands in `windows`: show that one to a person.
- Each build that runs shares these files, the half written one of this tree too. So a new form gets a file of a new name, as `payer.json` beside `who.json`.
- A file that several asks share can be gone between two looks, since `held` removes each old one: look by `touched`, or by `os.fstat` of the open file. One `getmtime` with no guard stopped every agent of a session for 40 minutes.
- **Nobody waits for a cache while Claude gives no answer** (90): the first ask that is silent or refused by a host writes since when into `silent/<model>.json`, each other one asks at once and says that same moment, and the first words of any reply end it.
- `window.py` reads them below `~/.local/state`, whatever `XDG_STATE_HOME` says. A scenario that writes limits names its files as the third part of its entry in `WINDOWS`.
- `try.py` runs on the `python3` of macOS, 3.9, and plays `window.py` too, so that file has no `match`. A name of the widgets that `window.py` begins to use joins the list in `doors`, or main breaks and no check of the window says so.
- Play the whole of `try.py` once before you land, or at a load above 75 its names, those of `CASES` and `PARTS`, in eight commands side by side: the whole does not end in 200 s then. A line of `docs/stories.toml` names those that show it, so one wrong case leaves the others green. A new case waits for a file or a line that shows the step, and for no number of seconds: five were red at a load of 130 for a limit of 2 s, a bound of 20 s, or a killed program that still stood. Name the words of the line too, such as `at its limit`: an ask that waits for the cache of another one also says that it waits, and a planted fault went unseen so.
- An ask reads `ask.json` once its process runs: a second ask in one folder waits for that.
- For a long real reply let haiku at low effort copy a long text of the question into a Python text: 19,600 tokens took 57 s.
- To time real replies: a `FURB_HOME` of its own, `furb ask` for each, and `furb watch` into a file with the clock before each line, where the first `flow` with `spent` says what came from the cache. End that `watch` first, since it begins the daemon anew.
- **The summary of a thought is the setting `thoughts`, off by itself** (86, against on, 40): it delays the first word by about a second, and of Opus and Sonnet it comes [only once the thought has ended](https://platform.claude.com/docs/en/build-with-claude/thinking/reference/blocks.md), too late to stop a wrong direction.
- What the program says at an error stands in https://code.claude.com/docs/en/errors.md, and in the program itself: find it by `mmap` in Python, since `grep -o` gave nothing.

## Accounts

| Question | Taken | Weight, and the strongest other |
|---|---|---|
| When an open conversation leaves the account that has it in its cache | With `list` as soon as one before it is free. With `reset` never while the cache lasts, since a move writes the past anew | 86. Once, when the list changed (72): one that never rests leaves the first account unused |
| What `/claude_accounts NAME` does | It writes the list anew with that one first, sets `order` to `list` and forgets its known limit | 85. A setting `first` (70) hides each later change of the list |
| How he signs in | `/claude_login NAME` runs `claude auth login` as a command, so a kill of the daemon cuts nothing | 88. A login of our own (0): a second truth |
| A key of the API in the environment | It answers unasked only where no subscription ever answered and `claude auth status` says `loggedIn: false`. Else the list offers it, and it comes after each subscription | 90. As an account like the others (0): it pays for what the subscription covers |
| Who sends a token | Claude Code alone, as [its terms](https://code.claude.com/docs/en/legal-and-compliance.md) want | 95. A request of furb itself (0) puts his account at risk |
| An account that Claude shut | All leave it alone for a day, and `/claude_accounts NAME` tries it at once | 88. As full (30) it was asked again and again |

- The environment is that of who began the daemon, which no window sees, so `accounts.py` writes `loose.json` for it.
- Play `claude auth login` with a folder in `CLAUDE_CONFIG_DIR`, a `BROWSER` of your own and a wrong code. It finds a login by `USER`, so a probe passes the real one.
- Never try `/limit-reset` of the window of Claude Code: it can use up a free reset.
- What one process says of the login does not hold for all: one "Not logged in" had stopped each session of the Mac. Each ask finds out for itself.
