# furb: the words of the command line

Load the skill `rust` before you change a line here. Who may do what and how a message finds its reader stand in the skill `design-people`.

- **A window begins again with the same words.** A newer build is tried and then taken with the words of the first start. So what a word asks of the session, such as that the agent of `--agent` lives, is asked at a first opening alone: later he may be gone, and the window would end or never take the new build.
- **Which session a word reaches hangs on `HOME` too**, and not on `FURB_HOME` alone. `FURB_HOME` also moves `furb.toml`, so it is no way to write `HOME`. Words that another program shall run, as in a pane, carry each of these variables, with absolute folders.
- **`env::current_exe` keeps a link on macOS alone.** On Linux it reads `/proc/self/exe`, which names the file behind the link. A program that must follow a landing through `target/ready` needs the path by which it was started.
- **What a person reads leaves by `tell` of `talk.rs`**: a terminal gets `~` for the home, and a pipe the whole path, since a shell opens no `~` inside of quotes (90, against a shorter path at each place that builds a text, 45: each new fault forgets it). An answer on stdout stays as the agent wrote it, also on a terminal, since people copy code from there (75, against shortening it too, 60). What the daemon says in the room stands whole in the log, and each client shortens it where it draws it. `xtask/check/usage.py` plays both ends.
- **An open window starts the daemon again within 50 ms of its end**, by `join` of site.rs, and with the program that it runs itself. So what must hold after an end, such as which build comes or that none shall come, stands in the folder of the session before the end, and is looked at once more after it. A step between the end and the next start loses that race.

## The list of sessions: what is asked and what comes back

The agreed form for the stories `keeps-sessions` and `goes-between`. A field or an act leaves this list once the contract of `src/sessions.rs` and `furb sessions --help` say it. Its reasons stand in the skill `design-people`. The kit `sessions` brings it into the window by its `look.py`, and to a command and an agent by its functions.

`furb sessions --json [<id>..]` prints `{"sessions": [row, ..], "wrong": [[id, why], ..]}`. A row:

| Field | What it holds |
|---|---|
| `id` | the name of its folder below `sessions/`. It never changes, and each act takes it |
| `name`, `named` | two to four words, and who gave them: `person`, `model`, or `words` for the first words that somebody said there |
| `folder`, `stands` | where it works, and whether that is `there`, `gone`, or its `own` place for one that began with no folder |
| `project` | `{"name": n, "root": path}`, one for all worktrees of a repository. A folder outside of git is a project of its own. A sign follows from `root` |
| `branch` | the branch, or the first signs of the commit. Null outside of git |
| `state`, `since`, `why` | the first of these that is true. `silent`: a daemon holds it and gives no answer in 2 s. `halted`: an agent cannot go on, and `why` says it. `asks`: a question waits for a person. `works`. `paused`. `rests`. `ended`: no daemon holds it, and nothing of it is lost. One function of `furb-session` gives this and the next two fields from a folder that is only read |
| `asks` | the questions that wait for a person: `[[agent, call, first line], ..]` |
| `does` | the first line of the newest ask that is open, else of the last word of a person |
| `begun`, `at` | `{"at": t, "by": who}`, and when it last heard something |
| `agents` | how many live |
| `pinned`, `group`, `archived` | what a person chose: a time, a name, a time, each null without |

`furb sessions --json --size <id>..` gives `{"sizes": {id: bytes}}`, for the rows that somebody sees, since one can be 80 GB in 100,000 files.

A word means an id first, then the start of one, then a name. The acts take one or more of them, each stands or fails by itself, and with `--json` each prints one line, `{"id": i, "did": true}` or `{"id": i, "why": text, "ends": [what still runs]}`. One that is done already is done.

| Act | What it does |
|---|---|
| `pin`, `group <name>`, `archive`, each with `--off` | Writes the choice, or takes it back. An archived one ends first |
| `pause`, `resume` | No model is asked for any of its agents, or again. An ended or silent one is refused with that word |
| `end` | Writes `ended` with who and when, then ends its daemon. With work under way it is refused with `ends`, and `--stop` stops that first, by a mark at each open job and a wait for its end, so also in a silent one. A window that is open reads who ended it and starts nothing. A first opening, a `furb say` or a press on its row takes the mark away and brings back all that it knew |
| `remove` | `end`, and once no supervisor of it lives, its folder goes to the trash of the system, whole and in one step. The folder in which it worked stays. A name that lies there already gets a number behind it, and on Linux its `.trashinfo` is written first |

The kit gives `look(kit="sessions", said={})` for the list and `said={"size": [ids]}` for the sizes.
