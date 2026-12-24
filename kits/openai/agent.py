"""openai: the models of OpenRouter, and of each other service that speaks as OpenAI does."""

# What follows is in no text that you read at your start. await read("furb://kits/openai/agent.py", span()) shows it.
COMMANDS = {"openrouter": "Sign in to OpenRouter"}
WORDS = {"openrouter": {"code": ""}}

import json as _json, shlex as _shlex

async def openrouter(code="", anew=False):
  """For a person who asks: sign in to OpenRouter on a page of his browser, which gives furb a key there for the models of all makers. code is what that page shows when the browser stands on another machine than furb. With a key that stands no page opens, unless anew=True."""
  waits = calls.get(getattr(me, "router", ""))
  if code:
    if not waits: raise Refused("no sign-in is waiting for a code: /openrouter begins one")
    await bash('umask 077; cat > "$TMPDIR/openrouter.part" && mv "$TMPDIR/openrouter.part" "$TMPDIR/openrouter.code"', code.strip())
    return "OpenRouter is checking the code."
  if waits and not anew: return "a sign-in is waiting for its page already: /openrouter anew=yes begins another"
  if waits: waits.cancel("since another sign-in began")
  signs = bash(_shlex.join(["python3", "-B", settings["folder"] + "/openai.py", "sign_in"]) + ' "$TMPDIR/openrouter.code"', _json.dumps({"services": settings.get("services") or [], "anew": anew}), timeout=1000, ok=(0, 1))
  me.router = signs.id
  said = await signs
  *_, kept, last = ["", "", *(row for row in said.split("\n") if row.strip() and row[0] != "[")]  # a browser that goes on has a line of its own at the end
  if last.startswith("Your key is in "): return last
  if not (key := re.fullmatch(r"(\S+ \S+) (.+)", kept)): raise Refused(f"nobody is signed in to OpenRouter: {last}")
  own = settings.get("services") or []  # as they are now, since he had minutes to change them
  one = {**next((one for one in own if one.get("name") == "openrouter"), {"name": "openrouter"}), "key": {"file": key[2]}, "signed": key[1]}  # another time each time, so each agent hears of a new key
  await config("kits.openai.services", [*(one if old.get("name") == "openrouter" else old for old in own), *[one] * all(old.get("name") != "openrouter" for old in own)])  # _served hears of it
  return f"{last}."

@on("kit")
def _served(name, *_):
  """A service changed, such as its key, so what waits for it is asked again at once, and a question to people about it goes away."""
  if name != __name__: return
  was, me.openai = getattr(me, "openai", None), settings.get("services")
  if was in (None, me.openai): return
  for words in ("no key of ", " refuses the key", " has no url in kits.openai.services"): _goes_on(words)
  if me.model.split("/")[0] in ("openrouter", *(one.get("name") for one in was + me.openai)): _again()
