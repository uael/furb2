# The kit codex: a subscription of ChatGPT answers

What holds for each provider of models stands in the skill `design-providers`.

- The source of truth for each address, header and field is the program codex, which is open: https://github.com/openai/codex, `codex-rs/backend-client` for limits and resets and `codex-rs/protocol/src/models.rs` for the parts of a message.
- `/backend-api/wham/rate-limit-reset-credits` gives each free reset with `status` and `expires_at`, and `available` is the status of one that he can still use. Only the count stands in `/wham/usage`. codex.py asks it once an hour, after a reply said `done`. `.../consume` uses one up: furb never asks that, since the person presses each reset himself.
- To ask the real server something, import `codex.py` in a script and take `credential(FILE)` and `heads(held)`. Print the keys of an answer with each id and mail left out.
- How a reply is asked, by gpt-6-luna at medium effort on 23 December 2026, 16 tries for each number:

| Option | Weight | Why |
|---|---|---|
| **As the call of one custom tool, with the past as calls and their outputs** | 92 | 1 of 16 first turns had no program that parses, 36 tokens out. It costs 114 tokens more in each ask, and one write of the past of an agent that began before. |
| As text | 0 | 7 of 16 first turns had none, 409 tokens out, and after an empty reply 15 of 16 stayed empty. A past of good programs teaches it: 0 of 16 were empty in a second and in a tenth turn. |
| As text, with a sentence that says that there is no tool | 40 | At the end of the instructions or of the past it mends the first turn, but 11 to 15 of 16 stayed empty after an empty one. |

- **What a person says after a program is a message of the user, and never a part of the output of the call** (95). These models take an output as data. In the fifth turn of a task a person changed the plan, and gpt-6-luna at medium effort went on as before in 8 of 8 tries when his words stood in the output. As a message 7 of 8 said that they follow it. The same holds for a question of another agent. All else stays in the output, since the server lets go of what the model thought before each message. kits/openai does the same.
- **`tool_choice` is `auto`** (84) and not `required` (70), since a call that must come takes thought away: in the middle of a task gpt-6.2-sol at medium effort thought in 30 of 48 replies with `auto` and in 17 with `required`, gpt-6-luna in 11 and 5 of 36. In 154 replies with `auto` each was a call. In words alone one came 1 time in 5 when luna was asked a question in prose: codex.py takes such words as the program.
- `try.py 'a person speaks'` plays the cases that you name in seconds. The whole takes a minute, once before you land.
- An image that a line names goes in as `input_image`, also in the output of a call. `IMAGE` stands in the programs of claude, openai and codex alike, since each runs alone, so change all three together. The same holds for `MADE_UP`, `TEXTS` and `ends`, by which a reply ends where the model makes up a result: `try.py` here is red when they differ.
- The foot of the window became a `row`, and from then on `window.py` showed no limit, with no fault anywhere. `foot` in `try.py` holds that now, on a row that it builds by hand: when `hints` of `crates/furb-window/widgets/window.py` changes, look at an image too. A scene of `xtask/check/window.py` has this kit off, so write `kits.codex.on = true` into its `furb.toml` first, or the image shows nothing of it.
- A row of the side has 15 columns for a note beside a name of 5 letters, since the side is 34 wide below 140 columns: count "until Thu 03:00" before you write a longer one.
- **A sign-in lets each agent go on that could not without it, in each session** (88): a hook runs `codex.py signed`, once for each agent, until the file of the login was written after the fault. The time decides and not the login (30), since one that OpenAI took back looks like one that serves. That a renewal by another process ends the wait too is right.
