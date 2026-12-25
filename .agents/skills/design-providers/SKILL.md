---
name: design-providers
description: Use before you change or judge a program that asks a model, such as kits/claude or kits/openai: how the past is sent, the cache, a cut reply, a limit, a login, accounts, the effort of a model, what a reply costs, or a setting: its file, its order, a secret, and the trust in what a cloned folder brings.
---
# Decisions: who answers for a model, and where a setting comes from

What a kit is stands in `design-kits`, how a decision is taken in `design`.

## Providers of models

A provider is a kit with a program, and an ask is a job: the turns come in as a file and the reply goes out as one. Claude has no
privilege. A reply survives a new daemon as a command does. The bytes sent are kept, and the next request must start with them, but
after a compaction.

Where the effort of a model stands, such as `high` in `opus/high`:

| Option | Weight | Why |
|---|---|---|
| **At the end of the name, with the efforts of each model in `kit.toml`, and the host splits both for the program** | 88 | One truth for `/model`, `/effort`, a task and a setting. A wrong one is refused before the ask, with those that fit, and the window offers them. |
| A state of its own beside the model | 64 | Each place that names a model, such as a copy, a task and a record, needs a second word. |
| Each program parses the name, as before | 40 | Three programs held three rules, no window could offer an effort, and a wrong one failed only at the provider. |

What fails begins with its class. The program itself waits for a reset, a busy host, a lost network, a hung reply, a login or a Claude Code
that updates itself (one that never answered here asks a person), so a kill of the daemon cuts no wait, and another model ends it. `too long` and `refused` end the ask, and with `needs a person` the agent says as its state, `stuck`, what it misses and what ends that. It asks no model until that is there, such as a kit that is on, another model or a sign-in, until a person speaks to it, or until he presses `try again` (90). Refused: a question to a person (20), since one missing kit gave him 41 of them with nothing to decide, and a reply that stays open in the daemon and waits (70).
A reply that was cut in the middle is asked again by the program too, after a line with `again`, which takes back its text (85). When the
engine asked again (70), three cuts in a row of a network that comes and goes stopped a task and asked a person.
A wait because a host gives no answer at all says `down` in its line, the moment since when, one and the same for all asks of this machine (88): by it the window shows one row for all agents, with the next try and a press for another model. Each program keeps that moment in its state until an answer comes. A reply that was cut says none, since the host did answer. A limit that ends more than 15 minutes later says its end there, rounded to ten minutes (85), since two answers of one host name it a second apart and made two rows: `for_long` in each program. Its words name the setting that lets another model go on, and by `down` with `limit` the kit `patience` tells each agent that asked.
When the accounts, their order, the credits or the fallback change, a reply that waits is asked again with them (80), since an ask holds the settings of its start.
Three programs hold these rules, so a repair of one is played against its two sisters in the same landing: of eight faults that a reader found in them, six stood repaired in one and not in another.

**A model at its limit gives way by the words of its program**: `limit: why [when it opens, the model that goes on]`. Each provider names its own next one in a setting `fallback`, so several stand in a row over all makers, and one hook in the kit `patience` goes and comes back for all of them, those of a stranger too (88). One list for all in one kit (55): the programs that wait inside know nothing of it. A host that is down ends no work and changes no model by itself (80): it is back in minutes, each try costs nothing, and a move writes the whole past anew. The line of the wait says which try comes and when, and `/model` asks at once.

**A reply that a safety check stopped is given once by another model**, which the setting `kits.claude.refused` names, and then the model before goes on (86): `refused: why [0 model]`, by the same hook. Claude itself stopped the same words 8 times of 8. To move for good (55) pays for the whole past at the other maker for one sentence, and to ask a person each time (40) stops the work of a night. It stays off until he names a model, since it can cost what he did not choose.
A sign-out is never shared between asks, and a limit always is. A person can lift a limit early, so a full account is tried again each half hour, and each minute by one ask alone while no other one serves (90): what Claude refuses costs no token. By each ask that waits (30), ten agents are refused at once.
While every account is full the requests wait in the program, with no model asked, and go on by themselves (92). An agent that plans by what is left (0) holds back work that a reset, one press of a person, sets free.

How a person knows which models there are, how much each reads and which one answered:

| Option | Weight | Why |
|---|---|---|
| **`who` of a program gives `has` for each name, an object of whole model names with the tokens that each reads, and `done` gives `version`** | 88 | The program alone knows its service, and keeps the list for a day. With no network the last list stands. |
| A row of its own for each model in `models()` | 45 | An agent that calls it reads hundreds of rows of OpenRouter. |
| The list of Anthropic by a request of furb | 0 | The token of a subscription may leave only through Claude Code. So a name such as `opus` stands for the version that its last reply told. |

A program that knows what a person had set elsewhere says it at the word `first`, and `first = true` stands in its `[provider]`: the section Settings says when furb asks.

A program says `done` before its own upkeep, so no slow disk or list of models holds back a reply.

The thinking of a reply is bound to the model, to the account and to each byte before it, the system text too. With another one the API drops it and
tells no error, or answers 400 ([prefix checks](https://platform.claude.com/docs/en/build-with-claude/preserved-thinking/prefix-checks)). Open models solved 6 to 23
points fewer tasks without theirs. So after a change of a provider send two asks of one agent to its stand-in and compare the bytes: the second begins
with the first. Then look at the cache reads of three live replies in a row, since right answers can miss the whole cache.
Make those live replies before you land, since a stand-in takes what the server refuses: a mark for the cache held in each try, and then stopped real agents within two minutes of its landing. Start the program of your tree in an empty folder with an `ask.json`
of `model`, `effort`, `system`, `history`, `agent` and `settings`, the table of the kit in the `furb.toml` of the person with its defaults. Its texts are real ones, such as skills, with a new number in the system text: Claude stops random words as unsafe, and a text that was sent before is read from the cache.

The thinking of a model is bounded by its effort and never turned off to save tokens (85): a model that must act without it writes the whole answer blind.

A task that cannot be done ends with `answer(Refused(why))`:

| Option | Weight | Why |
|---|---|---|
| **A last word of the call `answer` that holds the reason** | 85 | Who asked raises it, as each call that fails. An older engine sends none, and nothing changes. |
| A call of its own | 60 | Each reader of `answer` would need a second one. |
| The reason inside the value | 0 | A value can look like it. |

A model that writes on past its program makes up the results that it waits for. The provider ends the reply there, says so in a comment of
the program, and stops the model, so nothing is paid for the rest (86). `done` then holds `made_up`, `"result"` or `"tool"`, by which the window shows it to a person (90, against the words of the comment, 50: another provider says it in its own). A line inside a text of the program is none of it. Refused: a line of
the instructions alone (45), since models do it all the same. To run what follows (0), since it rests on a result that never was.

A provider says what a reply read as soon as the model tells it, so a reply that a fault or a person stops counts too, in the transaction that
ends it (88). What it had put out by then stays at what the provider last said: Claude tells it at the end alone. Refused: to guess it from the
length of the text (45), since the thinking stands in no text.

- A reply that its provider lost after a statement ran ends there, and the model hears that what stands above did run (92), unless the new text begins
  with the same statements. To run the new text too (0) made one program of two. To hold back each statement until the reply is whole (35)
  gives up streaming for a rare fault.
- Where a reply is the call of a tool, only what the program gave is its result. What a person says and what somebody asks follow as a message of the user (95): a model takes a result as data, and gpt-6-luna went on as before in 8 of 8 tries when a person changed the plan there. A new provider plays this once with a real model.

## Settings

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
| Which models are cheap, and which are for hard work | Two settings, `cheap` and `strong`, each a list. Where a model is named, in `start_agent`, `/model` or a setting of a kit, that name stands for the first of its list that answers now, and with none for the model of the session. A list that nobody set is that of the kits in their order: each `[provider]` names its own by `cheap` and `strong` | 85. An alias in each provider (40): written five times, and it names nobody else when he has no login there. OpenRouter names none, since each such model costs him money |
| When that name is resolved | Where it is named, so an agent always has a real model and keeps it while his list changes. Who begins one asks the programs; the start of a session asks none, so it takes the first that no file rules out | 82. At each reply (45): the model of an agent, and with it its cache, changes when an account rests |
| How to change one | Say it to furb, use the window, run `furb config <key> <value>`, or edit the file. All four write the same line and show the file, the old value and the new one | 90 |
| Why a value is so | `furb config` lists each key with its value, the file and line that gives it, and what it does | 92 |
| A mistake | A line that cannot be counts as not there, and all others hold. A file of settings that is no TOML, or that was emptied, counts as its last whole text, since each edit by hand passes through such a moment. The home of furb keeps that text in `whole`, so a session that begins then has it too: the rules of the guard stand in that file, and a session begins again at each word to one that had ended. furb names the file, the line, what it expects and the closest known key | 90. The defaults for a session that begins then (0): an agent did what a rule of the person refuses, and a message helps nobody who is not there. The last good value of each line, kept in the log (55): some 90 lines for a typo that is named at once. Refuse the file (40): one typo stops all. To leave out the torn line alone (55): below a torn `[head]` each line counts for the table above it |
| A value that cannot work | The command that would write it refuses: a model for which no kit that is on answers, a number below the `least` of its setting, which is 0 where a kit.toml names none. A hand can write such a model, and then the agent says what it lacks | 88. To fall back to another model (20): it can cost what he did not choose |
| A name that nobody knows in the file of a project | Told as `unknown`, and with no alarm, since a newer furb may know it. It goes by itself once the setting is there. In the file of the person it is a mistake, and so is a wrong value in either | 86. A mistake too (0): each person with an older furb saw a red block that he could not mend. Told in `/config` alone (55): a typo there is silent |
| When it acts | At once, with no restart. The change is an event of the log, so a session that plays again never reads the file of today. A key or a value is refused only by the files as they are now, not by the last look at them: a kit that was made just now can be turned on | 90 |
| Kits | `kit.toml` gives each setting its type, default and meaning, and the window makes the form from it. Your values stand under `[kits.<name>]` | 90 |
| A kit that does another thing for some models | Its own setting names them, as a list of tables. A value for some models of any setting, `[models."opus*".kits.compact]`, stood here and is gone: two walks over each file, a second order of rank and a renewal of all kits at each change of the model, some 170 lines for a value that nobody had set | 85. To keep it (60): one more way in which a value can win, which each reader of a setting has to know |
| What stays a text or stands together in `crates/furb-config` | The type of a setting, its key, the names of the texts (nothing for the engine, `/kernel`, a kit), the fields of a provider in `Kit`, and the setting that turns a kit on as the first of its settings | 75, as long as no fault comes from it. A type for each closes none that can be met today and takes more lines, counted by hand: some 23, 8, 12, 8 and 5. The place of a value is a type, `Layer`, since that took fewer |
| For one session | `config(key, value, place="session")`, `/config ... place=session` or `furb config --session` writes the `furb.toml` in the folder of the session, which wins over all others | 88. In the log alone (60): a second way to read a value and to name its place |
| A kit for one session | It stands in `.furb/kits` of the folder of the session, before those of the project, with the rights of one that came with the project. | 90. `kits` there (30): each agent has a folder of its name there, so an agent `kits` and its log would share it. `.kits` there (60): a kit `log` is taken for the log of an agent, and the session opens no more. In `.furb/kits` of the project (40): two sessions of one folder wrote over each other |
| Secrets | Never a value: `{ file = "..." }`, `{ env = "..." }` or `{ keychain = "..." }` | 92 |
| What furb itself writes | State, such as the last window, goes to the folder for state. The folder of the config holds only what a person wrote | 93 |

## Trust: what a folder brings

A folder that somebody cloned could hold a kit named `claude`, or a `kits.claude.command` in its file, and both ran at the first start. Now all of it waits until the person said yes, and what waits is as if it were absent: the next file gives the value, and the built-in kit of that name serves.

| Question | Taken | Weight, and the strongest other |
|---|---|---|
| What waits | `.furb` of the project as one thing: its `furb.toml` and all its kits. `/config trust` shows the names of the kits and the whole text of the settings | 90. Each kit and each value by itself (75): four more ideas and over 200 lines of Rust, for a choice among parts of one folder that nobody made. Only values that start something, as each kit declares (60): one that forgets to declare is a hole |
| What a yes holds | The setting `trust`, a list of `<name> <digest>`, with one digest over all files of `.furb`. After a pull that changes one of them all of it waits again: the values from before hold meanwhile, and its kits do not run | 88. A yes for the folder with no digest (60): it says nothing of what a later pull brings. A list of allowed programs (40): it does not see a kit that calls `bash` |
| Where it counts | In the file of the person alone, in the part for exactly this folder, or for the same one in the repository of a worktree | 88. In a part for a folder above too (30): a yes for `~/src` would take each clone below it |
| A folder that he writes himself | `*`, by `/config trust all`: all that it brings, now and later | 85. A yes for each edit (30): who works on kits of a project changes them each hour |
| Who says it | The session takes `/config trust ..` of a person itself, as `/allow`, and `Session::set` refuses it to an agent | 85. The engine asks (0): it cannot tell the session who typed |
| What furb writes for him | A value that `set` writes into the file of the project counts at once, and `kits.x.on true` with `place=here` or `project` takes `.furb` as it is now, also from an agent. While something waits there that he never said yes to, such a write is refused with that reason, since one digest would take the stranger's part too | 78. A person alone (60): an agent has `bash` anyway, and a kit that it makes for a project would need him each time |
| A worktree | The repository must know it: its git folder stands below `<repository>/.git/worktrees`, and the `gitdir` there names this folder | 90. To believe the `.git` of the folder (0): anybody writes one that names a repository he trusts |
| What a kit finds in the folder and would start, such as a server of `.mcp.json` or the code of a skill | It waits too. The kit hands over its name and its very text by `await call("trusts", {name: text})` before each run, and hears nothing or the whole sentence for the person. What waits stands in `handed.json` of the session, so a yes after a restart takes what he read, and `/config trust` shows it | 88. In the memory of the session (50): a restart between his look and his yes takes nothing. A list of each kit (30): he would say yes in several places |
| A link in `.furb`, or over `MOST` files or `LARGEST` bytes there | Only `*` takes it | 85. A digest of what the link leads to (45): that changes with no change in the folder |
