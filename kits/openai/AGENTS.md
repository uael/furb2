# The kit openai: each service that speaks the form of OpenAI

What holds for each provider of models stands in the skill `design-providers`. One kit serves each service that speaks the form of OpenAI, OpenRouter too (85): a service is a line in `kits.openai.services`, and no new program.

- The kit sends no temperature. A server of one's own can then take the likeliest word each time and loop on one word: look at this before you change a word of a text for such a model. An Ollama 0.23.2 did not.
- OpenRouter tells what a reply cost some seconds after it, also of one that was stopped: `GET https://openrouter.ai/api/v1/generation?id=<the id of its events>`. `xtask/bench/bench.py` reads it, and the kit does not yet.
- A model of Claude at OpenRouter gets three marks for the cache: at the end, at the system text, and at the message of the user before the last one, where agents that begin alike part. No paid ask has shown what they save.
- Where a reply is a call, what a person says after it is a message of the user and no part of the result: `kits/codex/AGENTS.md` says what a model does otherwise.

## Services that a key is enough for

- `SERVICES` in openai.py and `models` of kit.toml name the same ones, and try.py compares them. Each address answered a false key in the form of OpenAI. No true key was tried. The page where a person makes his key, the third field, comes from the docs of the service: deepseek, xai and nebius refuse a program with 403, so a look at the page proves nothing there.
- A key in a variable goes to the address of its own service alone: a service of the person with the same name and another address does not get it.
- He pays only for a model that somebody names. `who` asks such a service for its list, which is free, at most once a day.
- **A provider that furb does not know comes by `/add_provider NAME`** (90): its address and variable are taken once from https://models.dev/api.json, stand in his `furb.toml` where he sees them, and never change by themselves. That each variable of that list serves by itself (0) would send a key to whatever address somebody else's list names today.
- The steps to a key are numbered in the one sentence that says why, as `1. ..`: the window gives each a row, and the command at the end of one goes into the input by a press (88). A form of its own for a key (55) needs a door for each provider.
- That list calls some services by other names, as `google` for `gemini`, and says of most in `SERVICES` that they need a program of their own. So a name that furb serves takes the address here (88), and one with a sign-in is refused with the way to `/login`.
- What a service says of how much a model reads and what a reply cost holds over the same list.
- xAI and Gemini answer a wrong key with 400 and not 401, so its words are read.

## The sign-in

OpenRouter signs a person in by [PKCE](https://openrouter.ai/docs/guides/overview/auth/oauth). A `callback_url` on `http://localhost:<any port>` works, and without one the page shows a code to copy.

- `/openrouter_login` looks for a key first and opens no page when one stands (90). To wait in the window for that (20) sends the command too late.
- It prints two addresses with one proof: one comes back to a port of the machine of furb, the other shows a code for a browser elsewhere, as on a phone. The address of a page that found nobody holds the code too and is taken in place of one (88).
- **The code for furb is a UUID**: any other form is refused with 400. Six digits are what OpenRouter sends by mail to log a person in, and he wrote them into furb twice. So furb refuses 4 to 8 digits itself and says where they go, and tries any other form (90).
- A wrong code ends nothing, and `anew=yes` begins nothing while a sign-in waits (90): one press that came six times had opened six pages, each of which ended the one before.
- The field `signed` of the service is another one at each sign-in, so each agent hears of a new key by its settings (90). A key that OpenRouter took back shows only at the next ask.

## The models of the machine

- No `/v1/models` says how much a model reads now. Ollama says it as `context_length` in `/api/ps`, for a loaded model alone, LM Studio in `loaded_instances` of `/api/v1/models`, and llama.cpp as `n_ctx` in `/props`. `n_ctx_train`, `max_context_length` and `/api/show` name what it could read at most, which is no promise.
- Ollama cuts what is longer in silence, 4,096 tokens by default on a small machine, and no field of a request changes that: its person sets `OLLAMA_CONTEXT_LENGTH`. An agent needs 16,384, so less is refused with what to change. A `/api/generate` with the name of a model alone loads it, so `/api/ps` tells its number before the first ask.
- Ollama hears no `tool_choice`: a model may answer in text, or think and say nothing. With no model its `/v1/models` gives `"data": null`.
- `here()` looks at the ports of `kits.openai.local` when furb asks which models there are, and at each ask of one of them. No program watches them (30): a port that is off costs a look nothing.
- A server that says too late how much its models read is there, and what it read stands as last seen, in `here/<port>.json`. One that is off is `no network` and is asked again. One with no model is a question to the person.
- All of them are `local/<model>`, whatever server has them (86, against a name for each server, 60). A name that two have goes to the first port of the setting, and a service that a person named `local` himself wins.
- What is on this machine is asked with no proxy (`opened`): with one in the environment Python sends even a request to 127.0.0.1 there.
- `at_once` bounds the requests at a server for all sessions. With 0, as it stands, the server decides (82, against 1 for all, 55: it slows a server that has four places). The row is a folder of files that who waits holds by a lock, so a kill leaves it (88).

## Its tries

- `PLANTED` in try.py names each planted fault by its case, so a second one for the same case takes the place of the first with no word: give the case another name beside it.
- A planted fault that lets the program wait on ends the whole run by `TimeoutExpired`: plant what the program says at its end.
