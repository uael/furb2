# furb: the words of the command line

Load the skill `rust` before you change a line here. Who may do what and how a message finds its reader stand in the skill `design-people`.

- **A window begins again with the same words.** A newer build is tried and then taken with the words of the first start. So what a word asks of the session, such as that the agent of `--agent` lives, is asked at a first opening alone: later he may be gone, and the window would end or never take the new build.
- **Which session a word reaches hangs on `HOME` too**, and not on `FURB_HOME` alone. `FURB_HOME` also moves `furb.toml`, so it is no way to write `HOME`. Words that another program shall run, as in a pane, carry each of these variables, with absolute folders.
- **`env::current_exe` keeps a link on macOS alone.** On Linux it reads `/proc/self/exe`, which names the file behind the link, so an update never reached an open session there. What must follow an update asks `program()` of `furb-protocol`, and asks it at the start: once the link has moved, nothing says any more that it led here.
- **What a person reads leaves by `tell` of `talk.rs`**: a terminal gets `~` for the home, and a pipe the whole path, since a shell opens no `~` inside of quotes (90, against a shorter path at each place that builds a text, 45: each new fault forgets it). An answer on stdout stays as the agent wrote it, also on a terminal, since people copy code from there (75, against shortening it too, 60). What the daemon says in the room stands whole in the log, and each client shortens it where it draws it. `xtask/check/usage.py` plays both ends.
- **A line that is refused ends `talk` with an error**, so a loop that asks a person again takes that error and does not look for `refused`.
- **An open window starts the daemon again within 50 ms of its end**, by `join` of site.rs, and with the program that it runs itself. So what must hold after an end, such as which build comes or that none shall come, stands in the folder of the session before the end, and is looked at once more after it. A step between the end and the next start loses that race.
- **A session that stands keeps its furb**: `start` of site.rs leaves out the `FURB_ROOT` of who opens it when `build.json` names another `root`, and takes the program behind `link` when that is newer. So `FURB_ROOT` counts for a session that it begins, as each check needs. Six agents worked for ten minutes on kits of hours ago behind a window that was opened to try them.
- **What a daemon got behind `serve` goes on to every other build**: `words()` of build.rs hands it to a trial, to a newer furb and to an older one at a way back, and their clap refuses a word that they do not know, so the session would not begin. The checks also seek a daemon by `furb serve <room>`. So what is new for a start stands in a variable, as `FURB_BY`, or in the folder of the session.

## The list of sessions: what is asked and what comes back

The agreed form for the stories `keeps-sessions` and `goes-between`. A field or an act leaves this list once the contract of `src/sessions.rs` and `furb sessions --help` say it. Its reasons stand in the skill `design-people`. The kit `sessions` brings it into the window by its `look.py`, and to a command and an agent by its functions.

`furb sessions --json [<id>..]` prints the rows that the head of `src/sessions.rs` names. A row gets these too:

| Field | What it holds |
|---|---|
| `stands` | whether its folder is `there`, `gone`, or its `own` place for one that began with no folder |
| `since` | when its state began |
| `does` | the first line of the newest ask that is open, else of the last word of a person |
| `begun` | `{"at": t, "by": who}` |
| `agents` | how many live |
| `pinned`, `group` | what a person chose: a time and a name, each null without |

`furb sessions --json --size <id>..` gives `{"sizes": {id: bytes}}`, for the rows that somebody sees, since one can be 80 GB in 100,000 files.

A word means an id first, then the start of one, then a name. The acts take one or more of them, each stands or fails by itself, and with `--json` each prints one line, `{"id": i, "did": true}` or `{"id": i, "why": text, "ends": [what still runs]}`. One that is done already is done.

| Act | What it does |
|---|---|
| `pin`, `group <name>`, each with `--off` | Writes the choice, or takes it back |
| `pause`, `resume` | No model is asked for any of its agents, or again. An ended or silent one is refused with that word |
| `end` | Writes `ended` with who and when, then ends its daemon. With work under way it is refused with `ends`, and `--stop` stops that first, by a mark at each open job and a wait for its end, so also in a silent one. A window that is open reads who ended it and starts nothing. A first opening, a `furb say` or a press on its row takes the mark away and brings back all that it knew |

The kit gives `look(kit="sessions", said={})` for the list and `said={"size": [ids]}` for the sizes.

- An answer of a daemon that cannot be read is told as that, and never as silence. The field `was` went from the look `stands`, `sessions.rs` still asked for it, and each living session stood as `not answering` before a person. Before a field of an answer goes, `git grep -nw` its readers in all of `crates/` and `kits/`, also those that take it by the name of a field in a `Deserialize`.
