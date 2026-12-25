# furb-config: settings

What a kit may declare stands in the skill `kits`. What was decided on files, their order, a mistake, a kit for one session, a secret and trust, each with its weight, stands in the skill `design-providers`: load it before you change one of these.

## Settings

One Rust type holds the keys, and `own.toml` those of furb itself, as a kit names its own. The defaults, `furb config`, the form and the messages come from it, so none can
differ. One function reads the files and gives a value. Nothing else looks for a setting, so a test gets its own.

What the build added:

- `furb config <key> <value>` writes where the value comes from now: your file, or the part of it for this project. `--here` names that part,
  and `--project` names the file that the project shares. The word `default` takes a value out of the file.
- `FURB_HOME` moves `furb.toml` with all else that furb keeps, so a check never touches the file of a person.
- furb gives an editor no schema of `furb.toml` (88). One in Rust, made at each start, stood as a file in the home and was named by a comment in the file
  of the person (30). One that a program makes and ships beside the kits (45) moves the same idea to Python. Both judge a second time what furb judges
  itself, and differ from it one day: furb names each mistake with its line at once, in the window and by `furb config`. Nobody had asked for it.
- The daemon looks at the files each 0.5 s while someone looks on or work runs, and it reads them again when one has changed. A look costs some 9,000 instructions for each file, and there are 150: that was nearly all that a window and a daemon at rest did. So `changed` leaves out those beside a built program (90), since a newer furb comes in a folder of its own, and `reload()` reads what somebody changed there by hand: `xtask/check/cases/inplace.py`. The mark of the program itself is still compared: without it a session whose link led to another folder with the same program, or whose folder was away and came back, kept the old texts for good (`builds.py moves`, `unbuilt`). In turns, a seventh at each look (60), took a count that lives as long as the process. A wake by the system (45) needs a crate, or `unsafe` for each system, and still a look for what it misses.
- A setting that cannot be read never falls back to its default when a rule can stand there: the default lets go what the rule holds. So the last whole text of each file of settings stands in `whole` of the home of furb, and `xtask/check/cases/tornrule.py` holds it.
- A change is written into what the reader takes (88): into the last whole text when the file is empty. To refuse it there (72) leaves him with a file that he has to mend by hand. No line of comment goes with a key, since furb cannot know whether it is about that key: it stands before the next line that stays, and a list of tables stays one.
- A secret reaches the program of a kit as its place, and only that program reads it. A command that holds the secret itself is refused before
  the log has it. A program or a message that spells a secret out stands in the log, since the log keeps each word: give the place.
- One `Config` keeps where its texts came from (90): `again` and `set` need no caller that brings the built-in kits and the places. Handing
  both to each call (45) let a caller pair a config with the places of another one, and six call sites carried them.
- The reader of `toml_edit` checks each value by its type (88), and furb adds only what it does not know: a range, a list of names, a secret. A walk
  of our own over each value (50) said the same a second time, and the two differed on a date.
- `[models]` with a value in place of a table is told as wrong, and a `kit.toml` with a wrong type is refused whole.
- A folder of kits that cannot be read keeps the kits of before, and one line names it. A kit whose `agent.py` cannot be read is left out until it can, and is named too: who judges a file reads it as the one who uses it does, since a look that only opened it let one letter of Latin-1 end each session at its start. The mark of a file holds the time at which its rights changed, or nobody would look again.
- The kits of furb go only when a person or a landing takes them away (92). A deletion takes a folder entry by entry, so once the program beside them is gone, all that stood before stay. A second look for each kit that is gone (50) took thirty lines. One kit that goes while the program stands is off, and a line names it until it is back: `xtask/check/cases/kitgone.py`. To hold the texts in memory for good (60) would run a kit that a landing took away. `xtask/check/cases/unbuilt.py` and the test of this crate hold both.
- `off` acts on what runs (90): a reply whose kit was turned off is cut, and a kit that an agent loaded goes also when `off` changes no value,
  since that kit was off in the files before. To check at the start of a reply alone (30) let a provider that was off write for minutes.
  The program that was laid for the reply names its kit, so it is cut too when another kit that is on has the same model, and that one answers then (88). To ask by the model alone (0) let the one that was off write on. `xtask/check/cases/offtwin.py` holds it.
- **`furb = "0.6"` in a `kit.toml` is the oldest furb on which that kit runs** (88). It is looked at before all else in the file, since what a newer kit declares can be a word that this furb does not know, and then the fault named a setting where furb was too old. Such a kit is off, also where an older text of it ran: its settings of before would run beside code for another furb. The version stands once, in `[workspace.package]` of `Cargo.toml`, since a crate sees no version but its own. The text that he reads names the page that says how to install, and no command, until a release of furb stands at GitHub.
- Before you tighten what a kind of setting takes, read the `about` of each setting of that kind: a value with a meaning of its own, such as -1 for never, stands there in words alone, and a look at the defaults missed two. `least` in kit.toml names it now.
- Each setting has a `title` for a person beside its key (90, other names for the keys 30: they break each file that stands). One hand writes the titles of all kits, since they must agree.

## Trust: what a folder brings

What a cloned folder brings is as if it were absent until the person said yes to it. While a change of it waits, the values from before hold and its kits do not run.

- While a change of them waits, the settings to which he said yes are the last whole text of that file in `whole` (88). A folder of their own (60) kept that text twice. Without them (30) a pull of one line took each setting of the project away until his yes, the experts of a team too. In the log of each session (60) each value needs its file and its rank there.

- One digest covers `furb.toml` and all kits in `.furb`, `__pycache__` too, since Python runs what stands there. So a kit with modules of its own waits again after its first run, unless `*` takes the folder.
- It is no wall against an agent: one that has `bash` can write the file of the person. It stops what a folder does by itself, before anybody asked for anything.
- `xtask/check/cases/stranger.py` plays a stranger's folder, a pull, a restart and a yes that is taken back. `strange` in `xtask/check/settings.py` plays each way into a folder, and each way in which it could say yes for him.
- Before a yes he reads the settings of the project as they stand there, whole up to 4,000 signs, and past them how much is left (85). A sentence for each address that gets a key (70) needed 60 lines that guessed which text is one. `keystays` and `keynames` in `xtask/check/cases/` hold it.
- `furb config trust` in a terminal knows no session, so it says that such things are asked for in the session itself. `xtask/check/cases/handed.py` holds them.
- Not held by it: what a kit starts and does not hand over.
