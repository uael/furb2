# furb-config: settings

What a kit may declare stands in the skill `kits`.

## Configuration

furb-land had three JSON files that win over each other, five more files beside them that furb wrote itself, a layer for each key that a
change goes to, and 37 commits that repair settings. A person could not say where a value came from.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| Form | TOML. Comments stay when furb changes a file | 95 |
| Files | `~/.config/furb/furb.toml` is yours. `.furb/furb.toml` is what a project shares in git. What you alone want for one project stands in your file, under `[project."~/code/name"]`, and counts in the worktrees of that repository too, until one has a part of its own | 85. A third file that git ignores (70): each worktree lacks it, and it is easy to lose |
| Who wins | Your part for the project, then the project, then your file, then the default. Tables join key by key, and a list replaces a list | 88. Lists that join (45): nobody can take one value out |
| No file | furb works with none: it finds the login of Claude, and each key has a default | 95 |
| The model of the first start | That and the effort which he had set in Claude Code or Codex. Each kit with `first = true` in its `[provider]` says it at the word `first`, as `{"model", "at", "of"}`. The one that he used last and that can answer counts, and furb writes it into his new file with `# as in Claude Code` behind it | 88. A default that follows the other program for good (55): it changes furb behind his back |
| When it is asked | Beside a session that begins while he has no file, so no frame waits. What he says meanwhile waits for it, 5 s at most, and some 0.3 s with both programs | 88. Before the session opens (60): a program that hangs would hold the first frame. To let his words go on (40): they come 0.4 s after the start and went to the default, which can be a service where he has no login |
| How to change one | Say it to furb, use the window, run `furb config <key> <value>`, or edit the file. All four write the same line and show the file, the old value and the new one | 90 |
| Why a value is so | `furb config` lists each key with its value, the file and line that gives it, and what it does | 92 |
| A mistake | The key keeps its last good value and all others hold. furb names the file, the line, what it expects and the closest known key | 90. Refuse the file (40): one typo stops all |
| When it acts | At once, with no restart. The change is an event of the log, so a session that plays again never reads the file of today | 90 |
| Kits | `kit.toml` gives each setting its type, default and meaning, and the window makes the form from it. Your values stand under `[kits.<name>]` | 90 |
| For some models | `[models."opus*".kits.compact]` holds a value for the models that the pattern names. In one file it wins over the general one, and a later file wins over both. `on`, `model` and `order` are refused there. When the model of an agent changes, the daemon gives it each kit again with its settings, as an event of the log | 84. The sandbox resolves the patterns itself (78): a second place that knows them |
| For one session | `config(key, value, place="session")`, `/config ... place=session` or `furb config --session` writes the `furb.toml` in the folder of the session, which wins over all others | 88. In the log alone (60): a second way to read a value and to name its place |
| A kit for one session | It stands in `.furb/kits` of the folder of the session, before those of the project, with the rights of one that came with the project. The schema in the home names none | 90. `kits` there (30): each agent has a folder of its name there, so an agent `kits` and its log would share it. `.kits` there (60): a kit `log` is taken for the log of an agent, and the session opens no more. In `.furb/kits` of the project (40): two sessions of one folder wrote over each other |
| Secrets | Never a value: `{ file = "..." }`, `{ env = "..." }` or `{ keychain = "..." }` | 92 |
| What furb itself writes | State, such as the last window, goes to the folder for state. The folder of the config holds only what a person wrote | 93 |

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
- A folder of kits that cannot be read keeps the kits of before, and one line names it. A kit whose `agent.py` cannot be read is left out until it can, and is named too. The mark of a file holds the time at which its rights changed, or nobody would look again.
- The kits of furb go only when a person or a landing takes them away (92). A folder of the build that is gone as a whole keeps them all. One kit that is gone while the others stand stays for one more look, since a deletion takes a folder entry by
  entry. To hold the texts in memory for good (60) would run a kit that a landing took away. `xtask/check/cases/unbuilt.py` and the test of this crate hold both.
- `off` acts on what runs (90): a reply whose kit was turned off is cut, and a kit that an agent loaded goes also when `off` changes no value,
  since that kit was off in the files before. To check at the start of a reply alone (30) let a provider that was off write for minutes.
  The program that was laid for the reply names its kit, so it is cut too when another kit that is on has the same model, and that one answers then (88). To ask by the model alone (0) let the one that was off write on. `xtask/check/cases/offtwin.py` holds it.

## Trust: what a folder brings

A folder that somebody cloned could hold a kit named `claude`, or a `kits.claude.command` in its file, and both ran at the first start. Now all of it waits until the person said yes, and a thing that waits is as if it were absent: the next file gives the value, and the built-in kit of that name serves.

| Question | Taken | Weight, and the strongest other |
|---|---|---|
| What waits | Each kit in `.furb/kits` of the project, and each value of its `furb.toml` | 88. Only values that start something, as each kit declares (60): one that forgets to declare is a hole, and `guard` off, a first program or the address of `voice` look harmless |
| What a yes holds | The setting `trust`, a list of `kit <name> <digest of all its files>` and `<key> <digest of its value>`. What a pull changes waits again, and the value from before holds meanwhile | 88. The folder as a whole (60): it says nothing of what a later pull brings. A list of allowed programs (40): it does not see a kit that calls `bash` |
| Where it counts | In the file of the person alone, in the part for exactly this folder, or for the same one in the repository of a worktree | 88. In a part for a folder above too (30): a yes for `~/src` would take each clone below it |
| A folder that he writes himself | `*`, by `/config trust all`: all that it brings, now and later | 85. A yes for each edit (30): who works on kits of a project changes them each hour |
| Who says it | The session takes `/config trust ..` of a person itself, as `/allow`, and `Session::set` refuses it to an agent | 85. The engine asks (0): it cannot tell the session who typed |
| What furb writes for him | A value that `set` writes into the file of the project counts at once, and `kits.x.on true` with `place=here` or `project` takes that kit as it is now, also from an agent | 75. A person alone (60): an agent has `bash` anyway, and a kit that it makes for a project would need him each time |
| A worktree | The repository must know it: its git folder stands below `<repository>/.git/worktrees`, and the `gitdir` there names this folder | 90. To believe the `.git` of the folder (0): anybody writes one that names a repository he trusts |
| What a kit finds in the folder and would start, such as a server of `.mcp.json` or the code of a skill | It waits too. The kit hands over its name and its very text by `await call("trusts", {name: text})` before each run, and hears nothing or the whole sentence for the person. What waits stands in `handed.json` of the session, so a yes after a restart takes what he read, and `/config trust` shows it | 88. In the memory of the session (50): a restart between his look and his yes takes nothing. A list of each kit (30): he would say yes in several places |
| A kit with a link in it, or over `MOST` files or `LARGEST` bytes | Only `*` takes it | 85. A digest of what the link leads to (45): that changes with no change in the folder |

- The digest holds each file, `__pycache__` too, since Python runs what stands there. So a kit with modules of its own waits again after its first run, unless `*` takes the folder.
- It is no wall against an agent: one that has `bash` can write the file of the person. It stops what a folder does by itself, before anybody asked for anything.
- `xtask/check/cases/stranger.py` plays a stranger's folder, a pull, a restart and a yes that is taken back. `strange` in `xtask/check/settings.py` plays each way into a folder, and each way in which it could say yes for him.
- Before a yes he reads each address in a value, whole, with the secret that stands beside it: `sends` in `trust.rs` (88). Any text with `://` counts, also with no secret beside it, since a kit can take a key from the environment for a service that it knows. A mark in `kit.toml` for each setting that sends a key (55) leaves a hole where a kit forgets it. `keystays` and `keynames` in `xtask/check/cases/` hold it.
- `furb config trust` in a terminal knows no session, so it says that such things are asked for in the session itself. `xtask/check/cases/handed.py` holds them.
- Not held by it: what a kit starts and does not hand over.
