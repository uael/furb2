# The kit openai: each service that speaks the form of OpenAI

What holds for each provider of models stands in the skill `design-providers`. A number behind a way is its weight, and the skill `design` says how one is taken back.

One kit, `openai`, serves each service that speaks the form of OpenAI, with OpenRouter as one of them (85): a service is a line in
`kits.openai.services`, and no new program.

A server of one's own can take the likeliest word each time when a request names no temperature: the model then writes the same program again and loops on one word. The kit sends none yet. Look
at this before you change a word of a text for such a model, and send what its maker names.

OpenRouter tells what a reply cost some seconds after it, also of one that was stopped:
`GET https://openrouter.ai/api/v1/generation?id=<the id of its events>`. `bench/bench.py` reads it, and the kit does not yet.
