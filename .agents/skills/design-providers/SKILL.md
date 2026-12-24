---
name: design-providers
description: Use before you change or judge a program that asks a model, such as kits/claude or kits/openai: how the past is sent, the cache, a cut reply, a limit, a login, accounts, the effort of a model, or what a reply costs.
---
# Decisions: who answers for a model

What a kit is stands in `design-kits`, how a decision is taken in `design`.

## Providers of models

A provider is a kit with a program, and an ask is a job: the turns come in as a file and the reply goes out as one. Claude has no
privilege. A reply survives a new daemon as a command does. The bytes sent are kept, and the next request must start with them, but
after a compaction.

Where the effort of a model stands, such as `high` in `opus/high`:

| Option | Weight | Why |
|---|---|---|
| **At the end of the name, with the efforts of each model in `kit.toml`, and the host splits both for the program** | 88 | One truth for `/model`, `/effort`, a task and a setting for some models. A wrong one is refused before the ask, with those that fit, and the window offers them. |
| A state of its own beside the model | 64 | Each place that names a model, such as a copy, a task and a record, needs a second word. |
| Each program parses the name, as before | 40 | Three programs held three rules, no window could offer an effort, and a wrong one failed only at the provider. |

What fails begins with its class. The program itself waits for a reset, a busy host, a lost network, a hung reply, a login or a Claude Code
that updates itself (one that never answered here asks a person), so a kill of the daemon cuts no wait, and another model ends it. `too long` and `refused` end the ask, and with `needs a person` the agent says as its state, `stuck`, what it misses and what ends that. It asks no model until that is there, such as a kit that is on, another model or a sign-in, until a person speaks to it, or until he presses `try again` (90). Refused: a question to a person (20), since one missing kit gave him 41 of them with nothing to decide, and a reply that stays open in the daemon and waits (70).
A reply that was cut in the middle is asked again by the program too, after a line with `again`, which takes back its text (85). When the
engine asked again (70), three cuts in a row of a network that comes and goes stopped a task and asked a person.
When the accounts, their order, the credits or the fallback change, a reply that waits is asked again with them (80), since an ask holds the settings of its start.
A sign-out is never shared between asks, and a limit always is. A person can lift a limit early, so a full account is tried again each half hour, and each minute by one ask alone while no other one serves (90): what Claude refuses costs no token. By each ask that waits (30), ten agents are refused at once.
While every account is full the requests wait in the program, with no model asked, and go on by themselves (92). An agent that plans by what is left (0) holds back work that a reset, one press of a person, sets free.

How a person knows which models there are, how much each reads and which one answered:

| Option | Weight | Why |
|---|---|---|
| **`who` of a program gives `has` for each name, an object of whole model names with the tokens that each reads, and `done` gives `version`** | 88 | The program alone knows its service, and keeps the list for a day. With no network the last list stands. |
| A row of its own for each model in `models()` | 45 | An agent that calls it reads hundreds of rows of OpenRouter. |
| The list of Anthropic by a request of furb | 0 | The token of a subscription may leave only through Claude Code. So a name such as `opus` stands for the version that its last reply told. |

A program that knows what a person had set elsewhere says it at the word `first`, and `first = true` stands in its `[provider]`: `crates/furb-config/AGENTS.md` says when furb asks.

A program says `done` before its own upkeep, so no slow disk or list of models holds back a reply.

The thinking of a reply is bound to the model, to the account and to each byte before it, the system text too. With another one the API drops it and
tells no error, or answers 400 ([prefix checks](https://platform.claude.com/docs/en/build-with-claude/preserved-thinking/prefix-checks)). Open models solved 6 to 23
points fewer tasks without theirs. So after a change of a provider send two asks of one agent to its stand-in and compare the bytes: the second begins
with the first. Then look at the cache reads of three live replies in a row, since right answers can miss the whole cache.

The thinking of a model is bounded by its effort and never turned off to save tokens (85): a model that must act without it writes the whole answer blind.

A task that cannot be done ends with `answer(Refused(why))`:

| Option | Weight | Why |
|---|---|---|
| **A last word of the call `answer` that holds the reason** | 85 | Who asked raises it, as each call that fails. An older engine sends none, and nothing changes. |
| A call of its own | 60 | Each reader of `answer` would need a second one. |
| The reason inside the value | 0 | A value can look like it. |

A model that writes on past its program makes up the results that it waits for. The provider ends the reply there, says so in a comment of
the program, and stops the model, so nothing is paid for the rest (86). A line inside a text of the program is none of it. Refused: a line of
the instructions alone (45), since models do it all the same. To run what follows (0), since it rests on a result that never was.

A provider says what a reply read as soon as the model tells it, so a reply that a fault or a person stops counts too, in the transaction that
ends it (88). What it had put out by then stays at what the provider last said: Claude tells it at the end alone. Refused: to guess it from the
length of the text (45), since the thinking stands in no text.

- A reply that its provider lost after a statement ran ends there, and the model hears that what stands above did run (92), unless the new text begins
  with the same statements. To run the new text too (0) made one program of two. To hold back each statement until the reply is whole (35)
  gives up streaming for a rare fault.
- Where a reply is the call of a tool, only what the program gave is its result. What a person says and what somebody asks follow as a message of the user (95): a model takes a result as data, and gpt-6-luna went on as before in 8 of 8 tries when a person changed the plan there. A new provider plays this once with a real model.
