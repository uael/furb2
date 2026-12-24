# The kit rex: a pane beside the window

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| A pane of Rex | The kit `rex`, off by default: `pane(command)` runs one beside the window for a person to see and use, `p.screen()`, `p.type()` and `p.ended()` drive it, and `reveal(file)` opens a file where the person sits. It calls the command `rex` | 86. The skill of Rex alone (60): each agent learns its words again, and reads that a pane is gone as a command that ended with 3. A copy of an agent in each pane, as the adapter of Pi (40): the window of furb shows them all |

## The pane of an agent

`window.py` acts where the person sits, since the daemon knows no pane of his and can run on another machine. `panes.py` runs beside his window and asks Rex.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| What stands in the pane | One more window of the session, opened by the words that `opens(agent)` of the window gives | 92. The log of the agent, followed by a command (35): nobody can talk there |
| Who knows which pane an agent has | `panes.json` in the state folder of the kit, under a lock, for all windows of this machine | 90. The state of one window (40): two windows open two panes, and a restart in another pane forgets. The label of the pane (45): a person renames it, and a closed one leaves nothing |
| Did he close it, or did it go with the tab | It is gone while the pane of the window beside it stands: he closed it, and it stays closed | 88. Each pane that is gone (30): the setting then does nothing once he closed a tab |
| Where the next one goes | At the right of the window, then below in that column while each keeps 18 rows, then a tab of its own. A window under 110 columns is not cut | 86. Always beside (30): strips that nobody can read. Always tabs (55): he asked to see them beside his work |
| A pane in which he goes to another agent | It is the pane of that one from then on | 80. It stays that of the first (40): the key then leads to another agent than it names |
| The key in the view of main | It asks which agent | 78. It opens main once more (35): that is what the window shows |

- Rex says 3 for a pane that is gone, and another code when it does not answer. Only the first one means that somebody closed it.
- A pane that `rex split` makes does not have the environment of the one beside it. A test whose pane starts furb gives it `FURB_HOME` and `FURB_ROOT` in the command, or it opens a session in the real home of the person.
- Rex keeps a pane whose program failed at its start, so that a person can read why. `rex block call process` tells it by `last_exit`.
- `rex block inspect --json` writes the whole interface of a terminal, some 2,000 lines: take its exit code, and the places from `rex session inspect --json`.
- `seq 40 | xargs -P 10` over `try.py` shows what one run hides: a `rex wait` that outlived its `panes.py` wrote into the folder that went.
- A stand-in for `rex` works in the folder of the program that it serves: a lock file of the same name let both wait for each other for ever.
- `uv run -q --no-project kits/rex/real.py FOLDER` plays the whole way on the real Rex, in some 15 s, and draws the tab. Look at that image after each change of what a pane shows.
- A session that no app shows has panes of 80 by 25 cells, whatever its layout says, so a window there opens tabs alone. `rex block call -s B -b B resize` gives a pane its size, and `rex capture --format=vt` its screen with the colors.

## One name for a session and its pane

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| Who keeps the names equal | `panes.py` beside each window that is no pane of an agent: it hears `rex events` and looks at `label.json` of the session each second | 88. A look of the kit each 10 s (60): it is late, and what he renames in Rex reaches no session, since a window sends nothing without a key of his. The daemon (30): it knows no pane |
| Which name wins | The one that changed since both were last the same, kept in `panes.json`. That of the session when both changed, and at the first sight of a pane | 90. Always that of the session (45): a new name given in Rex is undone |
| The tab | It has the name of the pane while that is alone in it. A tab that he named for several panes keeps its own | 86. Never the tab (40): the lists of Rex show tabs |
| A pane in which the next session opens | The name of the one before is no word on this one: with no name of its own the pane is `shell` again | 90. The label is taken (0): the second session gets the name of the first |
| A session of another machine | Its pane keeps its label | 70. By ssh (55): each name would open one more link, and nobody asked for it yet |
| Which name an unnamed session gives | None. Its first words stand in the lists of furb alone | 75. The first words (60): a label then changes with no name given |

## Back, on, and at an hour

- `bring_back()` opens `furb --in` in a pane with the name of that session, and asks `furb --in <word> config model` first, since that starts no daemon and names the sessions when the word fits none (88). To open at once (40) shows the fault to the person alone.
- `hand_on()` asks the other session and waits for `I have it` (90). A pane that closes once the words are sent (20) can leave work that nobody has. It is refused while another agent has work or a command runs here, unless `leave=True` leaves that to this session (85): one with a server that runs all day could else never hand its work on.
- The pane closes by `/close_pane` of the window, given with `about="/"`: each window in Rex closes its own (88). The agent closes it by `$REX_BLOCK` (15): that is the pane in which the daemon began, and not that of a window. A window with a draft stays open and says so (92). A window hears such a command only within 5 s, so one that opens later closes nothing.
- A report at an hour is `schedule()` with a def that calls `pane()`, whose focus is false (90). A verb of its own (40) does the same with one more name.
- With no `side`, `pane()` cuts the window at the right while that has 110 columns, and else opens a tab (87). Always at the right (35): on the real Rex a session that came back and a report left 28 columns to the window in which the person types. Rex tells no size, so `stty` asks the terminal of the program in that pane.
- A pane has the environment of a login and not that of the agent, so `pane()` gives it the folder of furb behind its PATH, and `FURB_HOME` when that is moved.

## What Rex takes from a program, seen on 1.0.1

- The status by OSC 7501: a tab that is not in front shows it, the list of sessions too, and with the setting "Show system notifications" of Rex macOS tells it while Rex is in the background. `msg=` in base64 is what the person reads there, at most 2,048 bytes and with no sign of control. `kind=question` belongs to `blocked` alone.
- OSC 9 and OSC 777 are notifications of macOS by a setting of their own. A program that sends OSC 9 and the status tells one question twice. So the window asks `OSC 7501 ; ?` at its start, and calls by OSC 9 and a bell only where no answer came (90, both always 20).
- `rex block call -s S -b B program_status` gives what a program reports, also in a session that no app shows. Try it with `working` alone: `blocked` can bring a notice to the person.
- Images by the graphics protocol of Kitty: `a=q` is answered with OK, also in a session that no app shows. `CSI > q` is answered with `rex 1.0.1`, and `TIOCGWINSZ` holds the pixels of the screen, so nobody has to ask for those of a cell. The app draws with libghostty, as Ghostty does, so an image that stands right in a real Ghostty is the nearest proof with no window of the person. `rex new NAME --json -- PROGRAM` begins a session that no app shows, for a probe, and `rex session kill ID` ends it.
- The pages of Rex are Markdown with `.md` behind their address, and `docs/search.json` holds each section. `strings` on the program floods what an agent reads.
- `app=` of OSC 7501 is the key by which Rex picks an icon, and its reference holds no action, setting or word of the configuration that adds one: the icons of agents are compiled into its app. The names of icons in `rex.ui.pick` are for its lists alone.
- A new label of a block or a move sends `session_view_changed` in `rex events -s SESSION --json`, and that event does not hold the label: read it then by `rex window list -s BLOCK --json`, which gives the labels of all tabs and panes in one call. `window_label_changed` and `session_label_changed` hold it. A label has 128 characters at most.
- `docs/search.json` holds 1,306 sections: a search in it for a plain word such as `icon` prints 25,000 tokens, since the keywords of each setting stand there too. Seek a heading by its `href` first.
