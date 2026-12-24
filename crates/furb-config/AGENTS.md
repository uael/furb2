# furb-config: settings

What a kit may declare stands in the skill `kits`. What was decided on files, their order, a mistake, a kit for one session, a secret and trust, each with its weight, stands in the skill `design-providers`: load it before you change one of these.

## Settings

One Rust type holds the keys. The defaults, `furb config`, the form, the messages and the schema for an editor come from it, so none can
differ. One function reads the files and gives a value. Nothing else looks for a setting, so a test gets its own.

What the build added:

- `furb config <key> <value>` writes where the value comes from now: your file, or the part of it for this project. `--here` names that part,
  and `--project` names the file that the project shares. The word `default` takes a value out of the file.
- `FURB_HOME` moves `furb.toml` with all else that furb keeps, so a check never touches the file of a person.
- `furb config --schema` prints the JSON Schema of the folder where it runs, with each kit that stands there, on or off. In the part of
  another project any name of a kit passes, since that folder can hold kits of its own.
- The file of the person that furb makes begins with `#:schema ../../.furb/furb.schema.json`, which Taplo and Tombi follow from the place of
  the file. furb keeps that schema in its home: it writes it before the file, and again when a session opens or a kit or a setting changes.
  A file there that lacks the title of its schema is not of furb: it stays, and is told as a wrong setting is.
  Weight 88. An address (0) needs the network and knows no kit of this machine, and a whole path (0) holds on one machine alone.
- The file of a project has no such comment: no path leads from there to the home of each person. A copy of the schema in the project (35)
  would put the kits of one person into git. A file that a person made is never given the comment, since furb changes only the key asked for.
- The daemon looks at the files each 0.5 s while someone looks on or work runs, and it reads them again when one has changed.
- A secret reaches the program of a kit as its place, and only that program reads it. A command that holds the secret itself is refused before
  the log has it. A program or a message that spells a secret out stands in the log, since the log keeps each word: give the place.
- One `Config` keeps where its texts came from (90): `again`, `kept` and `set` need no caller that brings the built-in kits and the places. Handing
  both to each call (45) let a caller pair a config with the places of another one, and six call sites carried them.
- The reader of `toml_edit` checks each value by its type (88), and furb adds only what it does not know: a range, a list of names, a secret. A walk
  of our own over each value (50) said the same a second time, and the two differed on a date.
- A wrong line keeps its rank (92): the last good value of that line stands, and no weaker file shows through. Giving way to the next file (35)
  changes a value because of a typo elsewhere. `[models]` with a value in place of a table is told as wrong, a `kit.toml` with a wrong type
  is refused whole, and a schema that cannot be written stops no change of a setting.
- What the files ask and what another kit made of it stand apart, in `value` and `turned` of a `Key` (90). In one field (0) a kit that its need keeps off was told as turned off by a line that says on, and that
  false became the last good value of the line.
- A value that moved to another file is told to the log even when it is the same (85): else a restart with that file torn fell to the default.
- A folder of kits that cannot be read keeps the kits of before, and one line names it. A kit whose `agent.py` cannot be read is left out until it can, and is named too: who judges a file reads it as the one who uses it does, since a look that only opened it let one letter of Latin-1 end each session at its start. The mark of a file holds the time at which its rights changed, or nobody would look again.
- The kits of furb go only when a person or a landing takes them away (92). A folder of the build that is gone as a whole keeps them all. One kit that is gone while the others stand stays for one more look, since a deletion takes a folder entry by
  entry. To hold the texts in memory for good (60) would run a kit that a landing took away. `xtask/check/cases/unbuilt.py` and the test of this crate hold both.
- `off` acts on what runs (90): a reply whose kit was turned off is cut, and a kit that an agent loaded goes also when `off` changes no value,
  since that kit was off in the files before. To check at the start of a reply alone (30) let a provider that was off write for minutes.
  The program that was laid for the reply names its kit, so it is cut too when another kit that is on has the same model, and that one answers then (88). To ask by the model alone (0) let the one that was off write on. `xtask/check/cases/offtwin.py` holds it.
- Before you tighten what a kind of setting takes, read the `about` of each setting of that kind: a value with a meaning of its own, such as -1 for never, stands there in words alone, and a look at the defaults missed two. `least` in kit.toml names it now.
- Each setting has a `title` for a person beside its key (90, other names for the keys 30: they break each file that stands). One hand writes the titles of all kits, since they must agree.

## Trust: what a folder brings

A thing of a cloned folder that waits for the yes of the person is as if it were absent.

- The digest holds each file, `__pycache__` too, since Python runs what stands there. So a kit with modules of its own waits again after its first run, unless `*` takes the folder.
- It is no wall against an agent: one that has `bash` can write the file of the person. It stops what a folder does by itself, before anybody asked for anything.
- `xtask/check/cases/stranger.py` plays a stranger's folder, a pull, a restart and a yes that is taken back. `strange` in `xtask/check/settings.py` plays each way into a folder, and each way in which it could say yes for him.
- Before a yes he reads each address in a value, whole, with the secret that stands beside it: `sends` in `trust.rs` (88). Any text with `://` counts, also with no secret beside it, since a kit can take a key from the environment for a service that it knows. A mark in `kit.toml` for each setting that sends a key (55) leaves a hole where a kit forgets it. `keystays` and `keynames` in `xtask/check/cases/` hold it.
- `furb config trust` in a terminal knows no session, so it says that such things are asked for in the session itself. `xtask/check/cases/handed.py` holds them.
- Not held by it: what a kit starts and does not hand over.
