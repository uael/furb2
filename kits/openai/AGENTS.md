# The kit openai: each service that speaks the form of OpenAI

What holds for each provider of models stands in the skill `design-providers`. A number behind a way is its weight, and the skill `design` says how one is taken back.

One kit, `openai`, serves each service that speaks the form of OpenAI, with OpenRouter as one of them (85): a service is a line in
`kits.openai.services`, and no new program.

A server of one's own can take the likeliest word each time when a request names no temperature: the model then writes the same program again and loops on one word. The kit sends none yet. Look
at this before you change a word of a text for such a model, and send what its maker names.

OpenRouter tells what a reply cost some seconds after it, also of one that was stopped:
`GET https://openrouter.ai/api/v1/generation?id=<the id of its events>`. `bench/bench.py` reads it, and the kit does not yet.

Servers on the machine of the person, as their own documents of December 2026 and a real Ollama 0.23.2 say:

- Ollama answers at port 11434, LM Studio at 1234, and llama.cpp at 8080 in older releases and 9931 in newer ones.
- With no model, `/v1/models` of Ollama gives `"data": null` and no empty list.
- No `/v1/models` says how much a model reads now. Ollama says it as `context_length` in `/api/ps`, for a loaded model alone, LM Studio in `loaded_instances` of `/api/v1/models`, and llama.cpp as `n_ctx` in `/props`. `n_ctx_train`, `max_context_length` and `/api/show` name what the model could read at most, which is no promise.
- Ollama takes 4,096 tokens by default below 24 GiB of video memory, 32,768 below 48 and 262,144 above, and its form of OpenAI has no field for another number: a load by `/api/generate` with another `num_ctx` is undone by the next request at `/v1`. It cuts what is longer in silence, and `prompt_tokens` is then the bound itself. Its person sets `OLLAMA_CONTEXT_LENGTH` or the slider of the app. A `/api/generate` with the name of a model alone loads it, so `/api/ps` tells its number before the first ask.
- Ollama hears no `tool_choice`: a model may answer in text, or think and say nothing.

OpenRouter signs a person in by PKCE at https://openrouter.ai/auth, as https://openrouter.ai/docs/guides/overview/auth/oauth says. A `callback_url` on `http://localhost:<any port>` works. Without one the page shows a code to copy, for a browser on another machine, and one `code_challenge` serves both pages.

## The sign-in

- `/openrouter` runs `openai.py sign_in`, which prints two addresses with one proof: one comes back to a port of the machine of furb, the other shows a code for a browser elsewhere. The address of a page that found nobody holds the code too, so it is taken in place of one (88, against a sign-in for each way, 40: he would have to know before which one he needs).
- The key stands in `openrouter.key` beside the `furb.toml` of the person, mode 600, and `kits.openai.services` names it with the field `signed`. That field is another one at each sign-in, so each agent of each session hears of a new key by its settings (90). A program in each agent that watches the file (60) is one more process for each of them, up to a week.
- A key that OpenRouter took back shows only at the next ask, as `OpenRouter refuses the key`. `who` looks at the key and not at whether it holds.
