# The kit compact: what stays of a past that is too long

Each answer of a model says how long its past is. One that was asked before a cut speaks of the past from before, so `me.stale` names it. Ask that before you take any number from an answer: one line above that question took the old size for what stands before the first turn, so less of the work stayed and people read of 300,000 tokens at each reply.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| How the choice is asked | One question with a type: `keep`, `know`, and one more field for each kit that has something to ask, such as `skills_off` | 88. A question for each kit (60): each reads the whole past again. A sentence with no field (62): a model answers what the type asks |
| The order | What a kit gives as work is awaited first, while the past is whole, as `learn` does. Then the one question, then the cut, and each kit reads the disk again | 90. The choice first (40): what is learned then changes the texts that were chosen |
| One of these fails, or somebody stops it | A question of a kit is passed over and asked the next time. A choice that is stopped comes again once the past grew by a sixth | 88 |
| Other work of the agent meanwhile | It waits, by `Ask.first`. Only a person is answered. Two that ask for a compaction await the same one | 92. In turns with it (30): a model read four more files, so the past that had to shrink doubled |
| The past is too long already for these questions | They are taken back, the newest parts stay, and the agent reads where the whole of it stands | 85 |
| What stays word for word | What `keep` leaves beside the texts that stay by themselves, and 20,000 tokens at least, but never past `start` | 86. No less than 5,000 (40): nothing of the work of an owner stood after a compaction |
| A question that ended | What the agent asked itself, as the question of a compaction, stays for nobody who names it. A task of somebody else can stay, and says that it is over | 88. None that ended (72): a brief can hold rules for the work after it. Each as it stood (0): a small model named the question of its compaction, answered it again two replies later, and this went out as the answer of the task of a person, half done |
| What people said | The newest 8,000 tokens, of a longer message its two ends, with the call that finds the rest: `agent://NAME@ROW`, the past as it stood at that row | 78. All of it for ever (60): after some days it alone passes the bound of a start |
| The names that programs bound | Of those that `remember()` or the choice keeps the newest stand with signature and use, 6,000 characters, and the older ones by name. Of the others the newest stand in one line of 600 | 90. All that were ever kept with their use (45): one agent began with 17,700 characters of them |
| A start that is too large | `kits.compact.start`, 90,000 tokens, or 0.6 of the limit of a model that reads less, binds the first request after a compaction: less stays word for word, then the heaviest skills go off by name, then of what others asked at length the two ends stay with the call for the whole. It is filled to 92 % only, since a size is estimated until the model counts it: with 94 %, one of 53 starts in two hours stood at 91,878, by skills and rules with much code in them. `xtask/check/room.py` names each agent that passed it, with its heaviest parts. One that passes it by its skills and files while it works reads the six heaviest once | 88. Only to tell it (40): nobody has to follow a notice. To drop its own agent files too (20): it would work in its folder without its rules |
| What a person sees of it | One row, `Compacted the context  231k to 57k tokens`, and a press shows the summary. The size after comes with the next reply, and until then the row says `231k tokens before`. A question of any kit to its own agent stands so, by `crates/furb-window/widgets/inner.py`, and the kit words it by `@wrap("inner")` | 90. The question and its answer as talk (15). Nothing (35): he wonders why his agent forgot |
| Whether an agent reads in its turns how full its past is | No. `me.used` tells it, and the compaction begins by itself | 78 |
| The limit | 250,000 tokens, since what is learned and chosen comes on top. For some models `models."opus*".kits.compact.limit` | 80. 300,000 (70) |

## What the values cost

Measured on 23 December 2026 on the logs of ten agents at work here, all on one model of a million tokens.

- What fills a past: `xtask/check/room.py --grows --hours 1` gives each kind of turn with its tokens and the largest ones. Read those in the log, and take away what changed no act where it comes from. `read("agent://NAME")` is no measure: it gives texts that the model never read.
- A past grew by 6,000 tokens a reply. A compaction cost some 0.5 dollars at list price, and the first request after it 0.35.
- **`limit`.** A reply costs 0.09 dollars with a limit of 150,000, 0.068 with 200,000, 0.062 with 250,000, 0.060 with 300,000 and 0.063 with 400,000. These took what comes from the cache at 0.1 of the input. At 0.05, the price of Opus and Sonnet since 5.5, the least still lies near 250,000 for a past that grows by 5,000 a reply [calculated].
- **`rest`.** From some 150,000 tokens on, to write the past again after its cache ended costs as much as to shrink it before.
- **`keep`** hardly decides: what stays by itself, the skills and the agent files, was 40,000 to 60,000 tokens.
- **The size of a token.** 2.2 characters of code, logs and output, and of what agents ask each other, `DENSE`: with 3.1 for these 25 starts with many asks were 5 % too low, and with 2.2 within 1 %. 3.1 of prose, `PROSE`: what stays by itself and what people say. 13,500 tokens more stand before the first turn. These gave the first request within 3 % for 26 of 27.
- **What is read twice.** Lines of a file that stood there before were 0.6 % of all letters. So nothing takes older versions of a file out of a past.
- **A key in the past.** None of 12 answers `know` held a planted token, with a line that forbids it or without, so the question has no such line. `_cut()` takes out what has the form of a key, in `know` and in the parts that stay (85). What a person said and what an agent was asked keep theirs: he would have to give it twice (30).
