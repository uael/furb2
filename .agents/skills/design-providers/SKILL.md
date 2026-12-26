---
name: design-providers
description: Use before you change or judge what asks a model, as kits/models: the past that is sent, the cache, a cut reply, a limit, an account, what a reply costs. Or a setting: its file, its order, a secret, and the trust in what a cloned folder brings.
---
# Decisions: who answers for a model, and where a setting comes from

What a kit is stands in `design-kits`, how a decision is taken in `design`. What a provider reads and writes stands in `kits/PROVIDER.md`, and `kits/models/ask.py` is the one program that asks every maker.

## Providers of models

A provider is a kit with a program, and an ask is a job: the turns come in as a file and the reply goes out as one. Claude has no
privilege. A reply survives a new daemon as a command does. The bytes sent are kept, and the next request must start with them, but
after a compaction.

Where the effort of a model stands, such as `high` in `opus/high`:

| Option | Weight | Why |
|---|---|---|
| **At the end of the name, with the efforts of each model in what `ask.py models` tells, and `named` of `kits/models/ask.py` splits both for every maker** | 88 | One truth for `/model`, `/effort`, a task and a setting. A wrong one is refused before the ask, with those that fit, and the window offers them. |
| A state of its own beside the model | 64 | Each place that names a model, such as a copy, a task and a record, needs a second word. |
| Each program parses the name, as before | 40 | Three programs held three rules, no window could offer an effort, and a wrong one failed only at the provider. |

What fails begins with its class. The program itself waits for a reset, a busy host, a lost network, a hung reply, a login or a Claude Code
that updates itself, so a kill of the daemon cuts no wait, and another model ends it. `too long`, `too much` and `refused` end the ask. What only a person can end, the class `person` in `kits/models/common.py`, is a wait too: its line says what is missing and what ends that, such as `/login`, and it goes on once that is there or another model is taken. In the furb before the agent said that as its state, `stuck`, and asked no model until then (90, against a reply that stays open and waits, 70). One program holds all waits now, so this is one more of them. Refused: a question to a person (20), since one missing kit gave him 41 of them with nothing to decide.
A reply that was cut before its first line is asked again by the program too. One that was cut after it ends with the class `cut`: what ran, ran, and the agent is asked again with that in its past, so no text is taken back and no statement runs twice. In the furb before the program took its text back by a line `again` (85), since, when the engine asked again (70), three cuts in a row of a network that comes and goes stopped a task and asked a person. So a change here is played with three cuts in a row.
A wait because a host gives no answer at all says `down` in its line, the moment since when, one and the same for all asks of this machine (88): by it one row can stand for all agents, with the next try. The program keeps that moment in `$FURB_HOME/models/down` until an answer comes, and names it in the words of the line, which is what the window shows now. A reply that was cut says none, since the host did answer. A limit says its end there, rounded to ten minutes (85), since two answers of one host name it a second apart and made two rows.
When the accounts, their order, the credits or the fallback change, a reply that waits is asked again with them (80), since an ask holds the settings of its start.
**One program holds these rules, and a maker beside it only translates** (84, against a whole program for each maker, 40): of eight faults that a reader found in the three programs of before, six stood repaired in one and not in another. `kits/models/check.py` plays each of its cases with a stand-in for each maker that can meet it.

**A model at its limit gives way by the list `kits.models.fallback`**, in which several stand in a row over all makers. The program that waits reads it, takes the first one that can answer, and comes back by itself, since each reply looks anew (`pick`). The furb before had a setting for each provider and one hook that went and came back for all of them, those of a stranger too (88). One list for all in one kit (55) was refused then because the programs that wait inside knew nothing of it, and the program that waits holds the list now. A host that is down ends no work and changes no model by itself (80): it is back in minutes, each try costs nothing, and a move writes the whole past anew. The line of the wait says which try comes and when, and `/model` asks at once.

**A reply that a safety check stopped is given once by another model**, the next one of `kits.models.fallback`, and then the model before goes on (86). Claude itself stopped the same words 8 times of 8. To move for good (55) pays for the whole past at the other maker for one sentence, and to ask a person each time (40) stops the work of a night. It stays off until he names a model, since it can cost what he did not choose.
A sign-out is never shared between asks, and a limit always is. A person can lift a limit early, so a full account is tried again each half hour, and each minute by one ask alone while no other one serves (90): what Claude refuses costs no token. By each ask that waits (30), ten agents are refused at once.
While every account is full the requests wait in the program, with no model asked, and go on by themselves (92). An agent that plans by what is left (0) holds back work that a reset, one press of a person, sets free.

How a person knows which models there are, how much each reads and which one answered:

| Option | Weight | Why |
|---|---|---|
| **`ask.py models` gives each model by its name, with `reads`, the tokens that it reads, and `used` of a reply gives `model`, its exact name, and once `was`, when the name stands for another version now** | 88 | The program alone knows its service, and keeps the list, for a day where it has to ask a service for it. With no network the last list stands. |
| A row of its own for each model in `models()` | 45 | An agent that calls it reads hundreds of rows of OpenRouter. |
| The list of Anthropic by a request of furb | 0 | The token of a subscription may leave only through Claude Code. So a name such as `opus` stands for the version that its last reply told. |

A program that knows what a person had set elsewhere says it as `first` of what `ask.py models` gives: the section Settings says when furb asks.

A program says `done` before its own upkeep, so no slow disk or list of models holds back a reply.

The thinking of a reply is bound to the model, to the account and to each byte before it, the system text too. With another one the API drops it and
tells no error, or answers 400 ([prefix checks](https://platform.claude.com/docs/en/build-with-claude/preserved-thinking/prefix-checks)). Open models solved 6 to 23
points fewer tasks without theirs. So after a change of a provider send two asks of one agent to its stand-in and compare the bytes: the second begins
with the first. For Claude Code `python3 -B .agents/skills/design-providers/wire.py` does that in seconds and for nothing, and `python3 -B kits/models/check.py cache` for each maker. Then look at the cache reads of three live replies in a row, since right answers can miss the whole cache.
Make those live replies before you commit, since a stand-in takes what the server refuses: a mark for the cache held in each try, and then stopped real agents within two minutes. Start the program of your tree in an empty folder with an `ask.json`
of `agent`, `model`, `system`, `history`, `images` and `settings`, the table of the kit in the `furb.toml` of the person with its defaults, and with a `FURB_HOME` of its own. Its texts are real ones, such as skills, with a new number in the system text: Claude stops random words as unsafe, and a text that was sent before is read from the cache.

The thinking of a model is bounded by its effort and never turned off to save tokens (85): a model that must act without it writes the whole answer blind.

A task that cannot be done ends with `answer(Refused(why))`:

| Option | Weight | Why |
|---|---|---|
| **The call `answer` holds the reason in place of a value** | 85 | Who asked raises it, as each call that fails. An older engine sends none, and nothing changes. |
| A call of its own | 60 | Each reader of `answer` would need a second one. |
| The reason inside the value | 0 | A value can look like it. |

A model that writes on past its program makes up the results that it waits for. The provider ends the reply there, says so in a comment of
the program, `# furb ended this reply here: ..`, and stops the model, so nothing is paid for the rest (86). A reply that begins with a result or with a call of a tool becomes a program that raises why. In the furb before `done` held a field for it, by which the window showed it to a person (90, against the words of the comment, 50, since another provider said it in its own): one program says these words for every maker now. A line inside a text of the program is none of it (`MADE_UP` and `TEXTS` in `kits/models/ask.py`). Refused: a line of
the instructions alone (45), since models do it all the same. To run what follows (0), since it rests on a result that never was.

A provider says what a reply read as soon as the model tells it, so a reply that a fault or a person stops counts too, in the transaction that
ends it (88). What it had put out by then stays at what the provider last said: Claude tells it at the end alone. Refused: to guess it from the
length of the text (45), since the thinking stands in no text.

- A reply that its provider lost after a statement ran ends there, and the model hears that what stands above did run (92). To run the new text too (0) made one program of two. To hold back each statement until the reply is whole (35)
  gives up streaming for a rare fault.
- Where a reply is the call of a tool, only what the program gave is its result. What a person says and what somebody asks follow as a message of the user (95): a model takes a result as data, and gpt-6-luna went on as before in 8 of 8 tries when a person changed the plan there. A new provider plays this once with a real model.

## Settings

furb-land had three JSON files that win over each other, five more files beside them that furb wrote itself, a layer for each key that a
change goes to, and 37 commits that repair settings. A person could not say where a value came from.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| Form | TOML. Comments stay when furb changes a file | 95 |
| Files | `$FURB_HOME/furb.toml` is yours, below `~/.furb/home` where nobody set that variable. `.furb/furb.toml` is what a project shares in git. What you alone want for one project stands in `$FURB_HOME/projects/<its id>/furb.toml`, and counts in the worktrees of that repository too | 84. A part of your own file, `[project."~/code/name"]` (85 in the furb before). A file in the folder that git ignores (70): each worktree lacks it, and it is easy to lose |
| Who wins | Your part for the project, then the project, then your file, then the default. Tables join key by key, and a list replaces a list | 88. Lists that join (45): nobody can take one value out |
| No file | It works with none: furb finds the login of Claude, and each key has a default | 95 |
| The model of the first start | That and the effort which he had set in Claude Code or Codex, `first` of what `ask.py models` gives. That of Claude counts where somebody is signed in to Claude, else that of Codex. The session holds it, and his file says nothing until he sets one | 88. A default that follows the other program for good (55): it changes furb behind his back |
| When it is asked | As a session begins while no setting names a model: `Site::begin` waits for it, 20 s at most for a program | In the furb before beside a session that begins, so no frame waited, and what he said meanwhile waited for it, 5 s at most, and some 0.3 s with both programs (88). Before the session opens (60): a program that hangs would hold the first frame. To let his words go on (40): they come 0.4 s after the start and went to the default, which can be a service where he has no login |
| Which models are cheap, and which are for hard work | One setting, the table `names`: `cheap = ["haiku", "codex/gpt-6-luna"]`, and any other name that he makes up, as `strong`. Where a model is named, as for a new agent, in `/model` or in a setting of a kit, that name stands for the first of its list that answers now. `cheap` is that of the providers while nobody set it, by `names` of what `ask.py models` gives | 85. An alias in each provider (40): written five times, and it names nobody else when he has no login there. OpenRouter names none, since each such model costs him money |
| When that name is resolved | At each reply (`Site::provider`), so an agent takes a change of his list from its next reply on | In the furb before where it is named, so an agent always had a real model and kept it while his list changed (82, against at each reply, 45): the model of an agent, and with it its cache, changes when an account rests. That still holds for a list, so a long work takes a real model by its own name |
| How to change one | Say it to furb, use `/config`, or edit the file. All write the same line, by the line `set` of `crates/furb-protocol/src/lib.rs` | 90 |
| Why a value is so | `/config` lists each key with its value, the file and line that gives it, and what it does | 92 |
| A mistake | A line that cannot be counts as not there, and all others hold. furb names the file, the line and what it expects. **Not held now:** a file that is no TOML counts as not there as a whole (`joined`), so the defaults stand until it is mended. In the furb before it counted as its last whole text, since each edit by hand passes through such a moment, and the home of furb kept that text, so a session that begins then had it too: the rules of the guard stand in that file | 90 for the last whole text. The defaults (0): an agent did what a rule of the person refuses, and a message helps nobody who is not there. The last good value of each line, kept in the log (55): some 90 lines for a typo that is named at once. Refuse the file (40): one typo stops all. To leave out the torn line alone (55): below a torn `[head]` each line counts for the table above it |
| A value that cannot work | `set` refuses a value of another type, and a kit checks its own values. A model that nobody answers is taken, and then its wait says what it lacks. In the furb before the command refused that model too, and a number below the `least` of its setting | 88. To fall back to another model (20): it can cost what he did not choose |
| A name that nobody knows in the file of a project | Told as each other line that counts as not there. In the furb before as `unknown` and with no alarm, since a newer furb may know it, while it is a mistake in the file of the person | 86 for that. A mistake too (0): each person with an older furb saw a red block that he could not mend. Told in the list of the settings alone (55): a typo there is silent |
| When it acts | At once, with no restart. The change is an event of the log, so a session that plays again never reads the file of today. A key or a value is refused only by the files as they are now, not by the last look at them: a kit that was made just now can be turned on | 90 |
| Kits | `kit.toml` gives each setting its type, default and meaning, and the window makes the form from it. Your values stand under `[kits.<name>]` | 90 |
| A kit that does another thing for some models | Its own setting names them, as `limits` of the kit `compact`. A value for some models of any setting, `[models."opus*".kits.compact]`, stood here and is gone: two walks over each file, a second order of rank and a renewal of all kits at each change of the model, some 170 lines for a value that nobody had set | 85. To keep it (60): one more way in which a value can win, which each reader of a setting has to know |
| What stays a text in `crates/furb-daemon/src/settings.rs` | The type of a setting and its key | 75, as long as no fault comes from it. A type for each closes none that can be met today and takes more lines, counted by hand: some 23 and 8. The place of a value is a type, `Scope`, since that took fewer |
| For one session | `await call("furb", {"do": "set", "name": key, "value": value, "place": "session"})` writes the `furb.toml` in the folder of the session, which wins over all others | 88. In the log alone (60): a second way to read a value and to name its place |
| A kit for one session | It stands in any folder, and `kits.<name>.from` in the `furb.toml` of the session names that | 90. In a folder of the project (40): two sessions of one folder wrote over each other |
| Secrets | Never a value: `{ file = "..." }`, `{ env = "..." }` or `{ keychain = "..." }` | 92 |
| What furb itself writes | State goes into files and folders of its own in `$FURB_HOME`. `furb.toml` and `kits` there hold only what a person wrote or said | 93 |

## Trust: what a folder brings

A folder that somebody cloned could hold a kit named `claude`, or a `command` for that kit in its file, and both ran at the first start. Now all of it waits until the person said yes, and what waits is as if it were absent: the next file gives the value, and the built-in kit of that name serves. `Site::trust`, `brought` and `counts` in `crates/furb-daemon/src/site.rs` hold this, and `strangers.yes` and `strangers.address` in `check/stories.toml` play it.

| Question | Taken | Weight, and the strongest other |
|---|---|---|
| What waits | `.furb/furb.toml` of the project and each kit that it names by `from`, as one thing. The list of what counts as not there names the file | 90. Each kit and each value by itself (75): four more ideas and over 200 lines of Rust, for a choice among parts of one folder that nobody made. Only values that start something, as each kit declares (60): one that forgets to declare is a hole |
| What a yes holds | One digest over that file and the texts of these kits, which the index of furb keeps. After a pull that changes one of them all of it waits again, and none of its values holds meanwhile. Only the files right in the folder of a kit count, and none below it | 88. A yes for the folder with no digest (60): it says nothing of what a later pull brings. A list of allowed programs (40): it does not see a kit that calls `bash` |
| Where it counts | In the index of this machine, for exactly this file, so each worktree is asked for by itself | 88 for his part alone. In a part for a folder above too (30): a yes for `~/src` would take each clone below it |
| A folder that he writes himself | Not held now: each edit by hand waits for another yes. In the furb before `*` took all that a folder brings, now and later | 85 for that. A yes for each edit (30): who works on kits of a project changes them each hour |
| Who says it | Who may run a program here, by the line `set` with the name `trust`. **Not held now: an agent can say it for him**, since a line of an agent has the right of its person. In the furb before the session took it of a person alone, as a right that he gives, and refused it to an agent | 85. The engine asks (0): it cannot tell the session who typed |
| What furb writes for him | A value that `set` writes into the file of the project counts at once, since that takes `.furb/furb.toml` as it is now, also from an agent. **Not held now: such a write takes the part of a stranger along** that waits there. In the furb before it was refused then with that reason, since one digest would take the stranger's part too | 78. A person alone (60): an agent has `bash` anyway, and a kit that it makes for a project would need him each time |
| A worktree | It says its yes for itself. Which project it belongs to is read from its own `.git` (`shared`), and that decides on your private settings of the project alone | 90. To believe the `.git` of the folder for a yes (0): anybody writes one that names a repository he trusts |
| What a kit finds in the folder and would start, such as a server of `.mcp.json` or the code of a skill | It waits too. The kit asks him by `ask(bool, .., "@people")` for the very text that is about to run, and keeps what he read on `me`, as `trusts` in `kits/skills/agent.py` | 88 for one place in the furb before, by a call `trusts` that kept what waits in a file of the session. In the memory of the session (50): a restart between his look and his yes takes nothing. A list of each kit (30): he says yes in several places, and does so now |
| A link in `.furb`, or very many or large files there | Not judged now. In the furb before only `*` took it | 85. A digest of what the link leads to (45): that changes with no change in the folder |
