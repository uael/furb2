# furb-config: settings

What a kit may declare stands in the skill `kits`. A number behind a way is its weight, and the skill `design` says how one is taken back.

## Configuration

furb-land had three JSON files that win over each other, five more files beside them that furb wrote itself, a layer for each key that a
change goes to, and 37 commits that repair settings. A person could not say where a value came from.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| Form | TOML. Comments stay when furb changes a file | 95 |
| Files | `~/.config/furb/furb.toml` is yours. `.furb/furb.toml` is what a project shares in git. What you alone want for one project stands in your file, under `[project."~/code/name"]`, and counts in the worktrees of that repository too, until one has a part of its own | 85. A third file that git ignores (70): each worktree lacks it, and it is easy to lose |
| Who wins | Your part for the project, then the project, then your file, then the default. Tables join key by key, and a list replaces a list | 88. Lists that join (45): nobody can take one value out |
| No file | furb works with none: it finds the login of Claude, and each key has a default | 95 |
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
- `off` acts on what runs (90): a reply whose kit was turned off is cut, and a kit that an agent loaded goes also when `off` changes no value,
  since that kit was off in the files before. To check at the start of a reply alone (30) let a provider that was off write for minutes.
  One gap: `Session::turn` asks whether any kit that is on answers the model. With two kits for one model, the reply of the one turned off goes on.
- Open, and decided (88): what a project brings runs only after the person said yes to it. Today a folder that he clones can hold a kit named
  `claude`, or a `kits.claude.command` in its file, and both run at the first start. A setting `trust`, in the file of the person alone and by default
  in his part for that folder, lists `<kit> <digest of all its files>` and `<key> <digest of its value>`. `/config trust yes` accepts all that waits,
  and an agent cannot say it. It is read before the kits are found, so a kit that waits is as if absent and the built-in one of that name serves.
  What furb itself writes into an accepted kit, or with `place=project`, accepts the new digest. A question at the first start for the whole folder
  (60) says nothing of what a later pull brings, and a list of allowed programs (40) does not see a kit that calls `bash`.
