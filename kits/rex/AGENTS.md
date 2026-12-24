# The kit rex: a pane beside the window

It is off by default and calls the command `rex` (86). The skill of Rex alone (60): each agent learns its words again. A copy of an agent in each pane (40): the window of furb shows them all.

## The pane of an agent

`window.py` acts where the person sits, since the daemon knows no pane of his and can run on another machine. `panes.py` runs beside his window and asks Rex.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| What stands in the pane | One more window of the session, by the words that `opens(agent)` gives | 92. The log of the agent, followed by a command (35): nobody can talk there |
| Who knows which pane an agent has | `panes.json` in the state folder of the kit, under a lock, for all windows of this machine | 90. The state of one window (40): two windows open two panes. The label of the pane (45): a person renames it |
| Did he close it, or did it go with the tab | It is gone while the pane of the window beside it stands: he closed it, and it stays closed | 88. Each pane that is gone (30): the setting does nothing once he closed a tab |
| Where the next one goes | At the right, then below in that column while each keeps 18 rows, then a tab. A window under 110 columns is not cut | 86. Always beside (30): strips that nobody can read. Always tabs (55): he asked to see them beside his work |
| A pane in which he goes to another agent | It is the pane of that one from then on | 80. It stays that of the first (40): the key then leads to another agent than it names |

- Rex keeps a pane whose program failed at its start, so that a person can read why. `rex block call process` tells it by `last_exit`.
- `seq 40 | xargs -P 10` over `try.py` shows what one run hides, such as a `rex wait` that outlives its `panes.py`.
- `uv run -q --no-project kits/rex/real.py FOLDER` plays the whole way on the real Rex in some 40 s and draws the tab. Look at that image after each change of what a pane shows.
- A session that no app shows has panes of 80 by 25 cells, whatever its layout says: `rex block call -s B -b B resize` gives a pane its size.

## One name for a session and its pane

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| Who keeps the names equal | `panes.py` beside each window that is no pane of an agent: it hears `rex events` and looks at `named.person` and `named.model` of the session each second | 88. The kit (60): what he renames in Rex reaches no session, since a window sends nothing without a key of his. The daemon (30): it knows no pane |
| Which name wins | The one that changed since both were last the same. That of the session when both changed, and at the first sight of a pane | 90. Always that of the session (45): a name given in Rex is undone |
| The tab | It has the name of the pane while that is alone in it | 86. Never the tab (40): the lists of Rex show tabs |
| The next session in that pane | The name of the one before is no word on it | 90. The label is taken (0): it gets the name of another one |
| A session of another machine | Its pane keeps its label | 70. By ssh (55): each name opens one more link |
| A session with no name | It gives none | 75. Its first words (60): a label changes with no name given |

## Back, on, and at an hour

- `bring_back()` asks `furb --in <word> config model` first, since that starts no daemon and names the sessions when the word fits none (88). To open at once (40) shows the fault to the person alone.
- `hand_on()` waits for `I have it` (90). A pane that closes once the words are sent (20) can leave work that nobody has. What still runs refuses it, unless `leave=True` (85): a session with a server could else never hand its work on.
- The pane closes by `/close_pane`, given with `about="/"`: each window closes its own, and one with a draft stays and says so (88). By `$REX_BLOCK` of the agent (15): that is the pane in which the daemon began.
- A report at an hour is `schedule()` with a def that calls `pane()` (90). A verb of its own (40) is one more name for the same.
- With no `side`, `pane()` cuts a window of 110 columns, and else opens a tab (87). Always at the right (35): on the real Rex a session that came back and a report left him 28 columns to type in.
- A pane has the environment of a login, so `pane()` gives it the folder of furb behind its PATH, and `FURB_HOME` when that is moved. Else a test opens a session in the real home of the person.

## What Rex takes from a program, seen on 1.0.1

- The status by OSC 7501 shows in the list of sessions and at a tab that is not in front, and macOS tells it by a setting of Rex. The window asks `OSC 7501 ; ?` at its start, and calls by OSC 9 and a bell only where no answer came (90): both always (20) tell one question twice.
- `rex block call -s S -b B program_status` gives what a program reports. Try it with `working` alone: `blocked` can bring a notice to the person.
- No action, setting or word of the configuration gives a program its icon: `app=` picks one of those that are compiled into the app of Rex.
- `CSI > q` is answered with `rex 1.0.1`. The app draws images with libghostty, so a real Ghostty is the nearest proof with no window of the person.
- `rex new NAME --json -- PROGRAM` begins a session that no app shows, for a probe, and `rex session kill ID` ends it.
- `rex events` tells a new label by `session_view_changed`, which does not hold it: `rex window list -s BLOCK --json` gives the labels of all tabs and panes in one call.
- `rex block inspect --json` writes some 2,000 lines, and a plain word sought in `docs/search.json` of Rex 25,000 tokens: take the exit code of the one, and a heading by its `href` from the other.
