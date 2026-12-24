# The kit openai: each service that speaks the form of OpenAI

What holds for each provider of models stands in the skill `design-providers`. One kit, `openai`, serves each service that speaks the form of OpenAI, with OpenRouter as one of them (85): a service is a line in
`kits.openai.services`, and no new program.

A server of one's own can take the likeliest word each time when a request names no temperature: the model then writes the same program again and loops on one word. The kit sends none yet. Look
at this before you change a word of a text for such a model, and send what its maker names. An Ollama 0.23.2 is none of these: four equal requests with no temperature gave four different replies, so furb sends it none.

OpenRouter tells what a reply cost some seconds after it, also of one that was stopped:
`GET https://openrouter.ai/api/v1/generation?id=<the id of its events>`. `xtask/bench/bench.py` reads it, and the kit does not yet.

A model of Claude at OpenRouter gets three marks for the cache: at the end by the field `cache_control` of the request, at the system text, and at the message of the user before the last one, since agents that begin alike differ only after it. Its page on prompt caching allows both forms and four marks on blocks. No paid ask has shown what they save there.

Where a reply is a call, what a person says after it is a message of the user and no part of the result: kits/codex/AGENTS.md says what a model does otherwise.

Servers on the machine of the person, as their own documents of December 2026 and a real Ollama 0.23.2 say:

- Ollama answers at port 11434, LM Studio at 1234, and llama.cpp at 8080 in older releases and 9931 in newer ones.
- With no model, `/v1/models` of Ollama gives `"data": null` and no empty list.
- No `/v1/models` says how much a model reads now. Ollama says it as `context_length` in `/api/ps`, for a loaded model alone, LM Studio in `loaded_instances` of `/api/v1/models`, and llama.cpp as `n_ctx` in `/props`. `n_ctx_train`, `max_context_length` and `/api/show` name what the model could read at most, which is no promise.
- Ollama takes 4,096 tokens by default below 24 GiB of video memory, 32,768 below 48 and 262,144 above, and its form of OpenAI has no field for another number: a load by `/api/generate` with another `num_ctx` is undone by the next request at `/v1`. It cuts what is longer in silence, and `prompt_tokens` is then the bound itself. Its person sets `OLLAMA_CONTEXT_LENGTH` or the slider of the app. A `/api/generate` with the name of a model alone loads it, so `/api/ps` tells its number before the first ask.
- Ollama hears no `tool_choice`: a model may answer in text, or think and say nothing.

OpenRouter signs a person in by PKCE at https://openrouter.ai/auth, as https://openrouter.ai/docs/guides/overview/auth/oauth says. A `callback_url` on `http://localhost:<any port>` works. Without one the page shows a code to copy, for a browser on another machine, and one `code_challenge` serves both pages.

## Services that a key is enough for

- `SERVICES` in openai.py holds the address and the variable of each, with the page that says so, and `models` of kit.toml names each one, since furb must know which kit answers. try.py compares the two. Each address was asked once with a false key and answered in the form of OpenAI. No true key was tried.
- The docs of xAI name `api.grok.com` in December 2026, and `api.x.ai` still answers.
- A key in a variable goes to the address of its own service alone: a service of the person with the same name and an address of his own does not get it.
- He pays only for a model that somebody names. `who` asks such a service for its list of models, which is free, at most once a day.
- **A provider that furb does not know comes by `/add_provider NAME`** (90): its address and variable are taken once from https://models.dev/api.json, stand in his `furb.toml` where he sees them, and never change by themselves. `look.py` gives the window these names as he types, those whose key stands in his environment first (88, against a list that the kit holds itself, 30: it is old after a week). That every variable of that list serves by itself (0) would send a key to whatever address somebody else's list names today. 24 December 2026: 289 of its 330 providers speak as OpenAI does, 5 of them with a name of the person in the address, which stay by hand.
- That list says of OpenAI, Gemini, Groq and most others in `SERVICES` that they need a program of their own, and calls some by other names, as `google` for `gemini`. So a name that furb serves, by itself or by the variable of its key, takes the address here (88). One with a sign-in, such as OpenRouter or Claude, is refused with the way to `/login`: "openrouter does not speak as OpenAI does" was read as "furb cannot".
- The same list, read once a day for all sessions, fills in what a service does not say of itself: how much a model reads, and what a reply cost. Where a service says it, that holds.
- xAI and Gemini answer a wrong key with 400 and not 401, so its words are read.

## The sign-in

- `/openrouter_login` runs `openai.py sign_in`, which looks for a key first and opens no page when one stands, since the window may not know yet who answers (90). To wait in the window for that (20) sends the command too late: only a key or a press of his may speak for him.
- That program prints two addresses with one proof: one comes back to a port of the machine of furb, the other shows a code for a browser elsewhere. The address of a page that found nobody holds the code too, so it is taken in place of one (88, against a sign-in for each way, 40: he would have to know before which one he needs).
- **The code for furb is a UUID** (seen on 24 December 2026, asked with made up codes): `/api/v1/auth/keys` refuses one of that form with 403 and each other form with 400 `Invalid code`. Six digits are what OpenRouter sends by mail to log a person in, and he wrote them into furb twice, since "Enter the code" did not say which. So furb refuses 4 to 8 digits itself and says where they go. Any other form is tried (90), since OpenRouter can change it.
- A wrong code ends nothing, and `/openrouter_login anew=yes` begins nothing while a sign-in waits (90): a press that came six times in half a second had opened six pages, each of which ended the one before.
- Who sits elsewhere, as on a phone, sees no page that opens on the machine of furb: the row for another device gives the address too.
- The key stands in `openrouter.key` beside the `furb.toml` of the person, mode 600, and `kits.openai.services` names it with the field `signed`. That field is another one at each sign-in, so each agent of each session hears of a new key by its settings (90). A program in each agent that watches the file (60) is one more process for each of them, up to a week.
- A key that OpenRouter took back shows only at the next ask, as `OpenRouter refuses the key`. `who` looks at the key and not at whether it holds.

## The models of the machine

- `here()` looks at the ports of `kits.openai.local` when furb asks which models there are, and at each ask of one of them. No program watches the ports (30): a port that is off costs a look nothing, and one that never ends an answer costs one second.
- A server that names its models and says too late how much they read is there: it answers, and what it read stands as it was last seen. One that has no model is a question to the person at once, since no wait gives him one.
- All of them are `local/<model>`, whatever server has them (86, against a name for each server, 60: he would have to know which server has what). A name that two of them have goes to the first port of the setting. A service that a person named `local` himself, with a url, wins.
- What is on this machine is asked with no proxy and follows no way out of it (`opened`). With a proxy in the environment Python sends even a request to 127.0.0.1 there.
- What was seen last stands in `here/<port>.json` of the state, so a server that is off is `no network` and is asked again, and a model that nobody has is a question to the person. The list shows what answers now alone.
- An agent needs 16,384 tokens at least. Less is refused with what to change, since Ollama cuts what is longer in silence, and the agent then works without its instructions.
- `at_once` bounds the requests at a server of the machine for all sessions (`turn`), and a service of his takes the same word as a field. With 0, as it stands, the server decides: llama.cpp and LM Studio have places of their own, and Ollama takes one for each model, or what fits the memory with MLX, and lets the others wait with no word of it (82, against 1 for all, 55: it slows a server that has four places). The row is a folder of files that who waits holds by a lock, so a kill leaves it (88). A process that all sessions ask (40) must be started, found and ended.
- LM Studio says how much a model reads once it is loaded, so its first ask goes out unjudged.

## Its tries

- `PLANTED` in try.py names each planted fault by its case, so a second one for the same case takes the place of the first with no word: give the case another name beside it.
- A planted fault that lets the program wait on, as for a limit of minutes, ends the whole run by `TimeoutExpired`. Plant what the program says at its end, and not whether it ends.
