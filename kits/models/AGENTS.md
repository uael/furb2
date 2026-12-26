# kits/models: the one program that asks every maker

What holds for each provider of models stands in the skill `design-providers`, with its weights, and the contract in `kits/PROVIDER.md`. `ask.py` holds accounts, limits, waits, cuts and the cache, `common.py` what the makers share, and `claude.py`, `chatgpt.py` and `openai.py` only translate.

- `python3 -B kits/models/check.py` plays what makers do wrong, with a stand-in for each, in half a minute: the whole once before you commit, else a play by its name, as `check.py keeps`. `--plant` plays each planted fault, and is red when nobody saw one. `check/stories.toml` names the plays that show a story, so one wrong case leaves the others green.
- A new case waits for a file or a line that shows the step, and for no number of seconds: five were red at a load of 130. Play it in a copy where the maker and its stand-in begin 0 to 4 s late: that showed in a minute what GitHub broke by chance. Name the words of the line too, such as `at its limit`: a planted fault went unseen where any wait would do.
- These programs run on the `python3` of macOS, 3.9, with nothing installed, so they use no `match`.
- Each furb of a person shares the files below `$FURB_HOME/models`, that of a newer build too. So a new form gets a file of a new name.
- A file that several asks share can be gone between two looks, since `sweep` removes each old one: look by `touched`, or by `os.fstat` of the open file. One `getmtime` with no guard stopped every agent of a session for 40 minutes.
- An ask that waits looks for its `ask.json`, and ends once that is gone.
- **What it waits for is the reason alone** (90): the window says before it whether furb goes on by itself and when, by `until`, or what he presses, by `helps()`. A promise inside of the reason (0) was cut where it stood last, and stood there still once it went on.
- An image that a line of the past names goes to each maker as an image, also in the output of a call. `IMAGE`, `MADE_UP` and `TEXTS`, by which a reply ends where the model makes up a result, stand once, in `ask.py`.
- In a row of the side the time of a limit stands beside its share only while both have room: the longest, `resets Thu 03:00`, takes 26 columns with the span, the share and the gaps. Where the names leave less, each row says the time alone. Without the count the side cuts the share, which is what he looks for.

## Claude

- **A new process for each ask, which brings the whole past** (88): a kill, another account and a copy of an agent are the same case. One that stays open (62) gives its first word 0.7 s sooner, but it holds a second truth.
- **None stands ready**: Claude Code begins in 0.13 s, also with a past of 220,000 tokens. The first text comes after 0.53 s, and after 0.43 s with one that stood ready, and with 220,000 tokens after 0.72 and 0.61 s. In the furb before one stood ready while a person waits for each answer (88, against one for every agent at rest, 35, since each holds 100 MB). From his words to the request, at a load of 150: with a past of 35 KB 0.9 to 2.1 s, and 0.03 s when it stood ready, with one of 775 KB 2.0 to 5.2 s, and 0.7 to 1.7 s. That load is not measured since. If it comes back: its socket is named by a hash of all that it was begun with, so an ask with another past, account or effort begins its own, and it is a command and no reply (20), since an open reply holds up each hook that waits for the rest of the agent.
- **When requests write their past again**, `python3 -B check/tokens.py <folder of a session>` says for each reply how much, after which silence, by which account and why, and `wire.py` of the skill `design-providers` shows in seconds, for nothing, whether the real Claude Code sends two requests of one past alike: put what you suspect into its `history`. A proxy of your own stands as `ANTHROPIC_BASE_URL` in what `runs()` of a copy gives, and writes no header, since one holds the token.
- To play a refused ask of a real session again, build its past from the log: each row of the kind `reply` holds `["reply", model, same, rows]`, and from the first one on `past = past[:same] + rows`. Print counts alone: the words are of a person.
- **Claude takes four marks of the cache, and looks back 20 blocks from each.** Two of Claude Code stand in the system text and one is at the end, where `begin` sets ours too. The fourth stands where agents that begin alike part (90): before the last turn of a fork, and behind the row `first` at a new agent and after a cut, which wrote 15,000 tokens again without it. It stands there only while nothing of an agent's own past is in the cache: in each ask (0) it met `A maximum of 4 blocks .. Found 5`. What brings the fifth is not found, so an ask that is refused in these words goes out once more without the mark.
- The cache lives 5 minutes [from the start of the request](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) that wrote or read it last. So `keeps` in `ask.py` reads the past again each 250 s while a reply is written (92). By the agent (60) it would come too late, since that hears of a reply only at its end. An agent at rest has its last ask asked once more, twice at most (`keep`, 84): some 13 minutes of silence. After that a past written anew is no fault, whatever account answers. An hour for each write (0) costs 2 times the input at each of them.
- A reply ends at `message_delta` (90), since the line `result` of Claude Code comes 2 to 5 s later. Only the first reply of a model waits for it, since the price stands there alone.
- **Say which limit stopped an account, and why one is taken again** (90): `at its limit` beside a week that is half used reads as wrong.
- In the file of an account `full` says when its limit ends, and `tried` when it was asked last: one at its limit is asked each half hour all the same.
- **Of agents that begin alike at once with nothing in the cache, one asks, and the others once its first words came** (`waits`, 90, against each at once, 40). With a past of 20,000 tokens two of four real forks had written it all, and now one does: the others began 3 s later. A lock alone (20) helps none, since the cache then has no mark where they part. Nobody waits longer than `quiet`, or while the service gives no answer.
- **What a full disk does not take stays in the process** (`changes`, 90), and a reply that came is told as done before anything that may fail.
- For a long real reply let haiku at low effort copy a long text of the question into a Python text: 19,600 tokens took 57 s.
- To time real replies: a `FURB_HOME` of its own, `furb ask NAME` for each, and then its log, where the row `reply` has the moment of the ask and each row `wrote` that of a statement. End its `furb serve` afterwards.
- **The summary of a thought is the setting `thoughts`, off by itself** (86, against on, 40): it delays the first word by about a second, and of Opus and Sonnet it comes [only once the thought has ended](https://platform.claude.com/docs/en/build-with-claude/thinking/reference/blocks.md), too late to stop a wrong direction.
- What the program says at an error stands in https://code.claude.com/docs/en/errors.md, and in the program itself: find it by `mmap` in Python, since `grep -o` gave nothing.
- A limit is told by the words of a maker (`CLASSES`, 90), or by an end that comes with 429: a busy host and an account with no money left have that same status.

| Question | Taken | Weight, and the strongest other |
|---|---|---|
| When an open conversation leaves the account that has it in its cache | With `list` as soon as one before it is free. With `reset` never while the cache lasts, since a move writes the past anew | 86. Once, when the list changed (72): one that never rests leaves the first account unused |
| How he puts one account first | `/claude_accounts NAME`: it lays the list anew with that one first, sets `order` to `list` and forgets its limit. `free=2026-12-31` says until when it has a free reset, which only he knows | 85. A setting `first` (70) hides each later change of the list |
| How he signs in | `/login claude NAME` runs `claude auth login` | 88. A login of our own (0): a second truth |
| A key of the API in the environment | It answers unasked only where `claude auth status` says `loggedIn: false` | 90. As an account like the others (0): it pays for what the subscription covers |
| Who sends a token | Claude Code alone, as [its terms](https://code.claude.com/docs/en/legal-and-compliance.md) want | 95. A request of furb itself (0) puts his account at risk |
| An account that Claude shut | All leave it alone for a day, and a sign-in by `/login` tries it at once | 88. As full (30) it was asked again and again |

- The environment is that of who began the daemon, which no window sees: what stands there comes to it by `ask.py models`.
- Play `claude auth login` with a folder in `CLAUDE_CONFIG_DIR`, a `BROWSER` of your own and a wrong code. It finds a login by `USER`, so a probe passes the real one.
- Never try `/limit-reset` of the window of Claude Code: it can use up a free reset.
- What one process says of the login does not hold for all: one "Not logged in" had stopped each session of the Mac. Each ask finds out for itself (`Account.out`).

## ChatGPT

- GPT-5.6 and later [keep only what ends](https://developers.openai.com/api/docs/guides/prompt-caching) at the latest message or at a mark, `prompt_cache_breakpoint`. furb sends none, since Pi leaves such fields out with this sign-in. So a fork and a new agent may write their beginning again there: nobody measured it.
- The source of truth for each address, header and field is the program codex, which is open: https://github.com/openai/codex, `codex-rs/backend-client` for limits and resets and `codex-rs/protocol/src/models.rs` for the parts of a message.
- `/backend-api/wham/rate-limit-reset-credits` gives each free reset with `status` and `expires_at`, and `available` is the status of one that he can still use. Only the count stands in `/wham/usage`. `tends` in `chatgpt.py` asks it once an hour, after a reply said `done`. `.../consume` uses one up: furb never asks that, since the person presses each reset himself.
- To ask the real server something, import `chatgpt.py` in a script and take `held = credential(Account("codex", {"name": "x", "login": {"file": FILE}}))` and `heads(held)`. Print the keys of an answer with each id and mail left out.
- How a reply is asked, by gpt-6-luna at medium effort on 23 December 2026, 16 tries for each number:

| Option | Weight | Why |
|---|---|---|
| **As the call of one custom tool, with the past as calls and their outputs** | 92 | 1 of 16 first turns had no program that parses, 36 tokens out. It costs 114 tokens more in each ask, and one write of the past of an agent that began before. |
| As text | 0 | 7 of 16 first turns had none, 409 tokens out, and after an empty reply 15 of 16 stayed empty. A past of good programs teaches it: 0 of 16 were empty in a second and in a tenth turn. |
| As text, with a sentence that says that there is no tool | 40 | At the end of the instructions or of the past it mends the first turn, but 11 to 15 of 16 stayed empty after an empty one. |

- **What a person says after a program is a message of the user, and never a part of the output of the call** (95). These models take an output as data. In the fifth turn of a task a person changed the plan, and gpt-6-luna at medium effort went on as before in 8 of 8 tries when his words stood in the output. As a message 7 of 8 said that they follow it. The same holds for a question of another agent. All else stays in the output, since the server lets go of what the model thought before each message. `parted` in `common.py` holds that for each service with calls.
- **`tool_choice` is `auto`** (84) and not `required` (70), since a call that must come takes thought away: in the middle of a task gpt-6.2-sol at medium effort thought in 30 of 48 replies with `auto` and in 17 with `required`, gpt-6-luna in 11 and 5 of 36. In 154 replies with `auto` each was a call. In words alone one came 1 time in 5 when luna was asked a question in prose: `hear` takes such words as the program.
- **All agents with the same instructions share one `session-id` and one `prompt_cache_key`** (90), since the server looks for its cache by both. On gpt-6-luna, 24 December 2026, a fresh agent read 13,056 of the 13,523 tokens that it shared with one before it, and 0 of them with a key or a session of its own, 3 times of 3. An agent that went over to its own after the first ask (0) read nothing of its own past. With 12 agents at once, 60 asks in 15 s, 9 of 12 first asks read all, 2 a part and one nothing, each later ask read its past, and 52,000 tokens were new in place of 167,000 with sessions of their own. Not measured: pasts of over 100,000 tokens side by side. This server refuses `prompt_cache_breakpoint`.
- **The system text goes as the first message, of the role `developer`** (95), as the program codex 0.180.0 sends it. In the field `instructions` (0) the server keeps it out of its cache for gpt-6.3-astra: of 10,637 tokens 7,530 were new at each ask, $1.87 of the $2.64 of a task of 26 replies. As a message gpt-6.3-astra, gpt-6.2-sol and gpt-6-luna each read 11,160 of 11,213 tokens at the second ask, on 24 December 2026. So look at the reads of each new model at its second ask: what a sister of it keeps says nothing.
- **What a reply would cost comes from models.dev**, once a day (`looks`), by the list of OpenAI (86), since the server names no price and `usage` says 0 for `cache_write_tokens`, so what is new has the price of input. With none (20) the sum of all costs left out 1,126 replies of a day, some $165. A model that the list lacks has no price, and is never told as free.
- **What it thinks** comes as short titles, all at once when a thought ends: `response.in_progress` came after 1 s and all three titles of a thought of gpt-6.3-astra after 47 s, with `summary` as `auto` and as `detailed` alike (24 December 2026). They go out as `thinks`, for a person alone.
- **A sign-in lets each agent go on that could not without it, in each session** (88): `login` writes `signed` into the file of the account, and `ready` compares it with the moment of the fault. The time decides and not the login (30), since one that OpenAI took back looks like one that serves. That a renewal by another process ends the wait too is right.
- **A sign-in has its room on the disk before OpenAI is asked** (90): what renews one serves once, so a new one that could not be kept signed the person out for good. `trades` writes the blanks first, and puts the sign-in over them.
- **The `auth.json` of the program codex stays as it is**: `/login codex` writes a file of its own below `$FURB_HOME/models/keys`, since a key of the API and more of his stand there, and that program alone renews what it wrote. In the furb before a sign-in changed the tokens there (88), and to refuse it (60) left an agent that asks for one with a command that does nothing.
- While ChatGPT is at its limit an answer to any other ask ends the wait of all (`answers`), and else one ask of all that wait tries it (`takes`).

## Each service that speaks the form of OpenAI

One maker serves each service that speaks the form of OpenAI, OpenRouter too (85): a service is a line of `SERVICES` in `openai.py` or an account with its `url`, and no new program.

- No temperature is sent. A server of one's own can then take the likeliest word each time and loop on one word: look at this before you change a word of a text for such a model. An Ollama 0.23.2 did not.
- OpenRouter tells what a reply cost some seconds after it, also of one that was stopped: `GET https://openrouter.ai/api/v1/generation?id=<the id of its events>`. `openai.py` does not read it yet.
- A model of Claude at OpenRouter gets three marks for the cache: at the end, at the system text, and at the message of the user before the last one, where agents that begin alike part. No paid ask has shown what they save.
- Where a reply is a call, what a person says after it is a message of the user and no part of the result: the part on ChatGPT says what a model does otherwise.

### Services that a key is enough for

- Each address in `SERVICES` answered a false key in the form of OpenAI. No true key was tried. The page where a person makes his key, the third field, comes from the docs of the service: deepseek, xai and nebius refuse a program with 403, so a look at the page proves nothing there.
- A key in a variable goes to the address of its own service alone: a service of the person with the same name and another address does not get it.
- He pays only for a model that somebody names. `looks` asks such a service for its list, which is free, at most once a day.
- **A provider that furb does not know comes by `/login NAME`** (90): its address and variable are taken once from https://models.dev/api.json, stand in his `furb.toml` where he sees them, and never change by themselves. That each variable of that list serves by itself (0) would send a key to whatever address somebody else's list names today.
- The steps to a key are the lines `open` and `asks` of `ask.py login`, which any provider can write (88 for steps that the window draws). A form of its own for a key (55) needs a door for each provider.
- That list calls some services by other names, as `google` for `gemini`, and says of most in `SERVICES` that they need a program of their own. So a name that furb serves takes the address here (88).
- What a service says of how much a model reads and what a reply cost holds over the same list.
- xAI and Gemini answer a wrong key with 400 and not 401, so its words are read.

### The sign-in of OpenRouter

OpenRouter signs a person in by [PKCE](https://openrouter.ai/docs/guides/overview/auth/oauth). A `callback_url` on `http://localhost:<any port>` works, and without one the page shows a code to copy.

- Its page comes back to a port of the machine of furb. From a browser elsewhere, as on a phone, he pastes the address of the page that found nobody, which holds the code too (88). In the furb before a second address with the same proof showed him a code.
- **The code for furb is a UUID**: any other form is refused with 400. Six digits are what OpenRouter sends by mail to log a person in, and he wrote them into furb twice. So what holds no code is told to him at once, with what is wanted (`by_page`), and the page stays open (90).
- One press that came six times had opened six pages, each of which ended the one before (90 for one sign-in at a time): the window leaves the one before.
- `signed` in the file of the account is another one at each sign-in, so each agent hears of a new key (90). A key that OpenRouter took back shows only at the next ask.

### The models of the machine

- No `/v1/models` says how much a model reads now. Ollama says it as `context_length` in `/api/ps`, for a loaded model alone, LM Studio in `loaded_instances` of `/api/v1/models`, and llama.cpp as `n_ctx` in `/props`. `n_ctx_train`, `max_context_length` and `/api/show` name what it could read at most, which is no promise.
- Ollama cuts what is longer in silence, 4,096 tokens by default on a small machine, and no field of a request changes that: its person sets `OLLAMA_CONTEXT_LENGTH`. An agent needs 16,384, so less is refused with what to change. A `/api/generate` with the name of a model alone loads it, so `/api/ps` tells its number before the first ask.
- Ollama hears no `tool_choice`: a model may answer in text, or think and say nothing. With no model its `/v1/models` gives `"data": null`.
- `servers()` looks at the ports of `kits.models.ports` when furb asks which models there are, and at each ask of one of them. No program watches them (30): a port that is off costs a look nothing.
- A server that says too late how much its models read is there. One that is off, and one with no such model, is a wait that names the ports or the models that there are.
- All of them are `local/<model>`, whatever server has them (86, against a name for each server, 60). A name that two have goes to the first port of the setting, and a service that a person named `local` himself wins.
- What is on this machine is asked with no proxy (`opened`): with one in the environment Python sends even a request to 127.0.0.1 there.
- `at_once` bounds the requests at a server for all sessions. With 0, as it stands, the server decides (82, against 1 for all, 55: it slows a server that has four places). The row is a file for each place that who asks holds by a lock (`seat`), so a kill leaves it (88).
