"""openai: the models of OpenRouter, and of each other service that speaks as OpenAI does."""

# What follows is in no text that you read at your start. await read("furb://kits/openai/agent.py", span()) shows it.
COMMANDS = {"openrouter_login": "Sign in to OpenRouter. On a page of your browser, for the models of all makers", "openrouter": "/openrouter_login", "add_provider": "Add a provider of models. By its name at models.dev"}
WORDS = {"openrouter_login": {"code": ""}, "add_provider": {"name": "provider", "key": ""}}

import json as _json, shlex as _shlex

_OWN = "openrouter local openai gemini groq xai mistral deepseek together moonshot zai huggingface xiaomi cerebras fireworks nvidia deepinfra sambanova nebius novita siliconflow minimax vercel baseten cohere perplexity ollama-cloud".split()  # as in kit.toml
_SIGNED = "anthropic", "claude", "chatgpt", "codex"  # who asks these signs in, by a kit of their own

async def openrouter_login(code="", anew=False):
  """For a person who asks: sign in to OpenRouter on a page of his browser, which gives furb a key there for the models of all makers. code is what that page shows when the browser stands on another machine than furb. With a key that stands no page opens, unless anew=True."""
  waits, code = calls.get(getattr(me, "router", "")), code.strip()
  if re.fullmatch(r"\d{4,8}", code): raise Refused("OpenRouter sends these digits by mail to log you in, so type them into its page. Once you allow the key there, that page shows a code of 36 signs: this one is for furb")
  if code:
    if not waits: raise Refused("no sign-in is waiting for a code: /openrouter_login begins one")
    told = bash('umask 077; cd "$TMPDIR" && rm -f openrouter.code.no && cat > openrouter.part && mv openrouter.part openrouter.code && until [ -s openrouter.code.no ]; do sleep 0.2; done; cat openrouter.code.no', code, timeout=60)
    await asyncio.wait([told, waits], return_when=asyncio.FIRST_COMPLETED)
    if told.done(): raise Refused(f"{(await told).strip()}. The sign-in still waits for the code that its page shows")
    told.cancel()
    return "The sign-in has its answer."
  if waits: return "a sign-in is waiting for its page already"  # a press that came six times opened six pages, and each ended the one before
  signs = bash(_shlex.join(["python3", "-B", settings["folder"] + "/openai.py", "sign_in"]) + ' "$TMPDIR/openrouter.code"', _json.dumps({"services": settings.get("services") or [], "anew": anew}), timeout=1000, ok=(0, 1))
  me.router = signs.id
  said = await signs
  *_, kept, last = ["", "", *(row for row in said.split("\n") if row.strip())]
  if last.startswith("Your key is in "): return last
  if not (key := re.fullmatch(r"(\S+ \S+) (.+)", kept)): raise Refused(f"nobody is signed in to OpenRouter: {last}")
  own = settings.get("services") or []  # as they are now, since he had minutes to change them
  one = {**next((one for one in own if one.get("name") == "openrouter"), {"name": "openrouter"}), "key": {"file": key[2]}, "signed": key[1]}  # another time each time, so each agent hears of a new key
  await config("kits.openai.services", [*(one if old.get("name") == "openrouter" else old for old in own), *[one] * all(old.get("name") != "openrouter" for old in own)])  # _served hears of it
  return f"{last}."

async def add_provider(name, key=""):
  """Add a provider of models that speaks as OpenAI does, by its name at models.dev, such as helicone: then helicone/* answers. Its key is in its own variable, or in the variable or file that key names."""
  name = name.strip().lower()
  if key and not re.fullmatch(r"[A-Z][A-Z0-9_]*|[~./].*", key): raise Refused("a key stands in no message, since each of them is kept. Save it alone in a file, such as ~/NAME.key, and say /add_provider NAME key=~/NAME.key")
  if name in _SIGNED or name == "openrouter" and not key: raise Refused(f"furb has {name} already, so there is nothing to add: /login signs you in" + ", and /add_provider openrouter key=~/FILE takes a key that you have" * (name == "openrouter"))
  try: at = _json.loads(await bash(_shlex.join(["python3", "-B", settings["folder"] + "/openai.py", "provider", name, *[key] * bool(key)]), timeout=90))
  except Refused as no: raise Refused(str(no.out).strip() if hasattr(no, "out") else str(no))
  name = at.get("name", name)
  own = settings.get("services") or []
  one = {**next((one for one in own if one.get("name") == name), {}), "name": name, "url": at["url"], "key": at["key"]}
  await config("kits.openai.services", [*(old for old in own if old.get("name") != name), one])
  if at["lacks"]: return f"{name} is added and cannot answer yet: {at['lacks']}"
  return f"{name} answers at {at['url']} with the key in {next(iter(at['key'].values()))}. " + (f"It has {len(at['models'])} models, such as {name}/{at['models'][0]}: " if at["models"] else "") + f"/model {name}/ lists them."

@on("kit")
def _served(name, *_):
  """A service changed, such as its key, or the fallback, so what waits for it is asked again at once, and a question to people about it goes away."""
  if name != __name__: return
  was, me.openai_by = getattr(me, "openai_by", None), [settings.get("services") or [], settings.get("fallback")]
  if was in (None, me.openai_by): return
  for words in ("no key of ", " refuses the key", " has no url in kits.openai.services"): _goes_on(words)
  if me.model.split("/")[0] in ({"openrouter"} | {one.get("name") for one in was[0] + me.openai_by[0]} | set(_OWN if was[1] != me.openai_by[1] else ())): _again()
