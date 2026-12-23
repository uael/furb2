"""What waits for a service is asked again once that service changed, and nothing else is. A person signs in to OpenRouter, and all that waited for his key goes on."""
import json, os, sys, time

PLANTS = [
  ("a key leaves the question", '" refuses the key", ', ""),
  ("another service is lost", "*(one if old", "*(one if True or old"),
  ("what he set for OpenRouter is lost", 'next((one for one in own if one.get("name") == "openrouter"), {"name": "openrouter"})', '{"name": "openrouter"}'),
  ("the settings of before the page come back", '  own = settings.get("services") or []  #', '  own = _json.loads(signs.what[1][1])["services"]  #'),
  ("another key looks like the old one", ', "signed": key[1]', ""),
  ("who failed to sign in is told that he did", r're.fullmatch(r"(\S+ \S+) (.+)", kept)', r're.fullmatch(r"(\S*) ?(.+)", kept)'),
  ("a code goes to nobody", "if not waits: raise", "if False: raise"),
  ("a browser that goes on hides the key", ' and row[0] != "["', ""),
  ("two sign-ins run at once", 'if waits: waits.cancel(', 'if None: waits.cancel('),
  ("each setting asks again", "if was in (None, me.openai)", "if was is None"),
  ("a model of another kit is asked again", 'me.model.split("/")[0] in (', "me.model in (me.model, "),
  ("a new service wakes nobody", ": _again()", ": pass"),
]

def changes(texts, Walk):
  w = Walk(texts, ["openai"]); given = lambda **settings: w.step("kit", "openai", texts["openai"], settings)
  asked = lambda: [n for n, a in w.open.items() if a[0] == "reply"]
  given(services=[]); w.step("set", "model", "desk/x", None, None, None); w.step("ask", "ask9", "int", "work", [])
  first = asked(); given(services=[{"name": "desk"}]); second = asked()
  if len(second) != 1 or second == first: return f"after a change of its service {second} waits, and before it {first}"
  given(services=[{"name": "desk"}], quiet=5)
  if asked() != second: return "another setting asked again"
  w.step("set", "model", "opus", None, None, None); third = asked(); given(services=[])
  if asked() != third: return "a model of another kit was asked again"

def signs(texts, Walk):
  """He signs in: the setting names his key beside all else that he set, the question of who could not go on goes away, and it asks again."""
  desk, his = {"name": "desk", "url": "http://desk"}, {"name": "openrouter", "url": "https://openrouter.ai/api/v1"}
  def out(own, why="no key of OpenRouter in {}. /openrouter signs you in"):
    w = Walk(texts, ["openai"]); w.given = lambda services: w.step("kit", "openai", texts["openai"], {"folder": "/k", "services": services})
    w.given(own); w.step("set", "model", "openrouter/a/b", None, None, None); w.step("ask", "ask99", "int", "work", [])
    w.all = lambda kind: [(n, one[2]) for n, one in w.open.items() if one[0] == kind]
    w.give(w.all("reply")[0][0], None, f"needs a person: {why}"); return w
  def says(own, *want, since=None, why="no key of OpenRouter in {}. /openrouter signs you in"):
    w = out(own, why); w.command("/openrouter")
    [(name, (run, stdin, *_))] = w.all("bash")
    if "/openai.py sign_in " not in run or json.loads(stdin) != {"services": own}: return f"it runs {run} on {stdin}"
    if since is not None: w.given(since)
    w.give(name, [0, "https://a\nhttps://b\n2026-12-24 01:20:33 ~/.config/furb/openrouter.key\nSigned in to OpenRouter\n\n[a part of it still runs after its end]"])
    [(one, (key, value, *_))] = w.all("config")
    if (key, value) != ("kits.openai.services", [*want]): return f"it sets {key} to {value}"
    w.given(value); w.give(one, "it was changed")
    if w.all("ask") or len(w.all("reply")) != 1: return f"once he is signed in there are open {w.open}"
    if "Signed in to OpenRouter." not in str(w.furb.inbox) + str(w.furb.history) + str(w.said): return "nobody says that he is signed in"
  new = {"key": {"file": "~/.config/furb/openrouter.key"}, "signed": "2026-12-24 01:20:33"}
  if bad := says([], {"name": "openrouter", **new}) or says([desk, his], desk, {**his, **new}) or says([], desk, {"name": "openrouter", **new}, since=[desk]): return bad
  if bad := says([{**his, **new, "signed": "before"}], {**his, **new}, why="OpenRouter refuses the key: no (401)"): return bad
  w = out([]); w.command("/openrouter"); [(first, _)] = w.all("bash"); w.command("/openrouter"); [(second, _)] = w.all("bash")
  if first == second: return "a second sign-in did not begin"
  w.command("/openrouter code=http://localhost:1/x?code=y&z=1"); [_, (given, (_, stdin, *_))] = w.all("bash"); w.give(given, [0, ""])
  if stdin != "http://localhost:1/x?code=y&z=1": return f"the code goes out as {stdin}"
  w.give(second, [1, "https://a\nhttps://b\nOpenRouter gave no key: access_denied"])
  if w.all("config") or not w.all("ask") or "nobody is signed in to OpenRouter: OpenRouter gave no key: access_denied" not in str(w.furb.inbox): return f"after a refusal there are open {w.open}, and it read {w.furb.inbox}"
  w.command("/openrouter code=x")
  if w.all("bash") or "no sign-in waits" not in str(w.furb.inbox): return f"a code with no sign-in gives {w.open} and {w.furb.inbox}"

SCENES = {"a service that changed": changes, "a person signs in to OpenRouter": signs}
BEGUN = "me.router = lasts.id"  # a sign-in that waits for its code

def signs_in(w):
  """He signs in to OpenRouter from the window: he refuses first and reads why, then he allows it, and what he said is answered with nothing more to press."""
  import importlib.util, stat
  from kills import ROOT
  spec = importlib.util.spec_from_file_location("openai_try", ROOT / "kits/openai/try.py"); spec.loader.exec_module(its := importlib.util.module_from_spec(spec)); its.begin()
  w.until("to main +script"); w.kill()
  toml, tools = w.base / "home/furb.toml", w.base / "tools"
  toml.write_text(toml.read_text().replace('"script"', '"openrouter/maker/one"') + f'[[kits.openai.services]]\nname = "openrouter"\nurl = "{its.served["url"].replace("/v1", "/api/v1")}"\n')
  tools.mkdir(); (tools / "open").write_text(f'#!/bin/sh\necho "$1" >> {tools}/opened\n'); (tools / "xdg-open").write_text((tools / "open").read_text())
  (tools / "browser").write_text(f'#!/bin/sh\nuntil test -e {tools}/may; do test -d {tools} || exit; sleep 0.1; done; rm {tools}/may\nexec {sys.executable} -B {ROOT}/kits/openai/try.py browse "$1"\n')
  for one in tools.iterdir(): one.chmod(0o700)
  w.env = {**w.env, "PATH": f"{tools}:{os.environ['PATH']}", "BROWSER": f"{tools}/browser %s", "OPENROUTER_API_KEY": ""}
  def opened(many):
    """Each press opened one page more, also in the browser that this window finds."""
    end = time.monotonic() + 60
    while not (tools / "opened").exists() or len((tools / "opened").read_text().split()) < many: assert time.monotonic() < end, f"no page opened:\n{w.text()}"; w.rest(0.1)
  its.script[:] = [(200, {}, its.called(json.dumps({"program": "say('I am back')"})))] * 3
  w.daemon()  # the one that stands knows no BROWSER, and would open these pages in the browser of who runs this
  w.open(); w.until("openrouter/maker/one is not ready. no key of OpenRouter"); w.type("are you there?\r"); w.until("are you there")
  its.served["page"] = "refuses"; w.type("/openrouter\r"); w.until("OpenRouter +signing in"); w.until("Allow a key for furb"); w.shown("signing")
  w.press(*w.find("Open the page again")); opened(1)
  assert not its.codes and "signing in" in w.text(), "another browser than that of this scenario took the page"
  (tools / "may").touch(); w.until("Nobody signed in: the page gave no key, since it was not allowed there"); w.shown("failed")
  assert (tools / "opened").read_text().startswith(its.served["url"][:-3] + "/auth?callback_url="), "the page did not open again"
  its.served["page"] = "allows"; w.type("\r"); w.until("Allow a key for furb")
  w.press(*w.find("Use a browser on another")); w.until("Which code does the page show"); opened(2)
  code = its.browse((tools / "opened").read_text().split()[-1]); w.type(code + "\r")
  w.until("OpenRouter +signed in"); w.until("(?s)Your key stands in .*openrouter.key,\\s+since\\s+20"); w.shown("signed"); assert " failed: " not in w.text(), w.text(); w.type("\x1b"); w.until("I am back")
  path = w.base / "home/openrouter.key"
  assert path.read_text() == its.KEY and stat.S_IMODE(path.stat().st_mode) == 0o600, "the key is not his alone"
  assert its.asked[-1][2] == "Bearer " + its.KEY, "the model was asked with another key"
  kept = [p for p in w.base.rglob("*") if p.is_file() and p != path and p.stat().st_size < 1 << 26 and its.KEY.encode() in p.read_bytes()]
  assert not kept, f"the key stands in {kept}"
  assert 'name = "openrouter"' in toml.read_text() and "signed = " in toml.read_text(), toml.read_text()

WINDOWS = {"router_in": ('say("heard")', signs_in, {".keep": ""})}
WINDOW_PLANTS = {"router_in": ('send(command=f"/openrouter code=', 'print(f"/openrouter code=')}
