# The kit compact: what stays of a past that is too long

A number behind a way is its weight, and the skill `design` says how one is taken back.

Each answer of a model says how long its past is. One that was asked before a cut speaks of the past from before, so `me.stale` names it.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| How the choice is asked | One question with a type: `keep`, `know`, and one more field for each kit that has something to ask, such as `skills_off` | 88. A question for each kit (60): each is a reply that reads the whole past again. A sentence with no field (62): a model answers what the type asks and passes over the rest |
| The order | What a kit gives as work is awaited first, while the past is whole, as `learn` does. Then the one question, then the cut, and each kit reads the disk again | 90. The choice first (40): what is learned then changes the texts that were chosen |
| One of these fails, or somebody stops it | A question of a kit is passed over, and what it did not learn is asked the next time. A choice that is stopped comes again once the past grew by a sixth | 88. No compaction (10) |
| Other work of the agent meanwhile | It waits, also while a question of the compaction waits for a command. Only a person is answered. The same rule, `Ask.first`, lets the setup of an agent come before its first work | 92. In turns with it (30): a real model read four more files of 12,000 tokens while it learned, so the past that had to shrink doubled |
| A kill in the middle | The log plays it again up to where it stood, as for each program | 95 |
| The past is too long already for these questions | They are taken back, the newest parts stay, and the agent reads where the whole of it stands | 85. Ask them of the short past (30): it knows nothing of what it is asked |
| What stays word for word | What `keep` leaves beside the texts that stay by themselves, and 20,000 tokens at least | 86. No less than 5,000 (40): the skills and files of an owner pass `keep` alone, so nothing of its work stood after a compaction |
| What people said | The newest 8,000 tokens stay word for word, and the agent reads how many older messages went and the call that finds them, `agent:NAME@ROW`, the past as it stood at that row. `agent:NAME` alone gives the past of now, where they are gone. `forget()` itself keeps them all | 78. All of it for ever (60): after some days it alone passes the bound of a start |
| The names that programs bound | `remember(name)` keeps one with its signature and its use, or the choice names it. Of the others the newest stand in one line of 600 characters | 90. The newest 200 with their types (50): a long life binds thousands, and the def of the first day falls out |
| A start that is too large | Past `kits.compact.start`, 80,000 tokens, the agent, or for the first agent the people, read the size and the six heaviest texts, once for each set of texts | 84. Only the bar of the window (55): an agent sees none |
| What a person sees of it | One row in the room, `Made its past shorter  231k to 57k tokens`, and a press shows what the agent still knows. A question of any kit to its own agent stands so, by `window/inner.py`, and the kit words it by `@wrap("inner")` | 90. The question and its answer as talk (15): 20 lines of raw text in the middle of the work. Nothing (35): he wonders why his agent forgot. What the window computes for it comes from the calls and not from lines heard, since a new version of the file has heard none |
| The limit | 250,000 tokens, since what is learned and chosen comes on top and must end below 300,000. For some models `models."opus*".kits.compact.limit`, for one session `place="session"` | 80. 300,000 (70) |

## What the values cost

Measured on 23 December 2026 on the logs of ten agents at work here, all on one model of a million tokens. Read a row of `done` for a reply: its size, then what was read from the cache, written and answered.

- A past grew by 6,000 tokens a reply. A compaction took four replies and some 0.5 dollars at list price, and the first request after it 0.35, since it writes 60,000 to 75,000 tokens anew.
- **`limit`.** Over a whole life a reply then costs 0.09 dollars with a limit of 150,000, 0.068 with 200,000, 0.062 with 250,000, 0.060 with 300,000 and 0.063 with 400,000. So 250,000 is within 3 % of the cheapest, and ends below 300,000 with what is learned and chosen.
- **`rest`.** From some 150,000 tokens on, to write the past again after its cache ended costs as much as to shrink it before.
- **`keep`** does not decide here: three of four choices named next to no part, and what stays by itself, the skills and the agent files, was 40,000 to 60,000 tokens. So less stays when a skill is turned off, and not by a lower value.
- **The size of a token.** 2.2 characters of code, logs and output, `DENSE`, from 1.9 to 2.4 over ten agents, by the line through all their requests. 3.1 characters of prose, `PROSE`, which is what stays by itself and what people say. 13,500 tokens more stand before the first turn. These three give the first request of an agent, at its start and after a compaction, within 3 % for 26 of 27, and within 6 % for the last. With 2.2 for all, the notice of a start that is too large told 85,610 of one that had some 64,000.
- In these four compactions `know` held each open ask with its next step, the rules and the paths, and in the five replies after each, which were read, one agent played one check again and no other did work twice. What went was read again from files, 5,000 to 20,000 tokens in the five replies after it.
- **A key in the past.** Haiku and Sonnet wrote `know` for a past with a planted token, 12 answers in all, 6 with a line that forbids to write a key and 6 without. None held the token, and each named the file where it stands. So the question has no such line.
