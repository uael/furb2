"""What waits for a service is asked again once that service changed, and nothing else is. A person signs in to OpenRouter, and all that waited for his key goes on."""
import json, os, subprocess, sys, time

PLANTS = [
  ("a key is written down", 'if key and not re.fullmatch(', 'if None and not re.fullmatch('),
  ("a new provider takes the place of all", '[*(old for old in own if old.get("name") != name), one]', '[one]'),
  ("a key leaves the question", '" refuses the key", ', ""),
  ("another service is lost", "*(one if old", "*(one if True or old"),
  ("what he set for OpenRouter is lost", 'next((one for one in own if one.get("name") == "openrouter"), {"name": "openrouter"})', '{"name": "openrouter"}'),
  ("the settings of before the page come back", '  own = settings.get("services") or []  #', '  own = _json.loads(signs.what[1][1])["services"]  #'),
  ("another key looks like the old one", ', "signed": key[1]', ""),
  ("who failed to sign in is told that he did", r're.fullmatch(r"(\S+ \S+) (.+)", kept)', r're.fullmatch(r"(\S*) ?(.+)", kept)'),
  ("a code goes to nobody", "if not waits: raise", "if False: raise"),
  ("the digits of a mail go to OpenRouter", 'if re.fullmatch(r"\\d{4,8}", code): raise', "if False: raise"),
  ("a wrong code is told as a right one", "if told.done(): raise", "if False: raise"),
  ("each press opens a page", "if waits: return", "if None: return"),
  ("who wants another key gets none", '"anew": anew', '"anew": False'),
  ("a key that stands is a sign-in that failed", 'if last.startswith("Your key is in "): return last', "if False: return last"),
  ("another fallback reaches nobody", '[settings.get("services") or [], settings.get("fallback")]', '[settings.get("services") or [], None]'),
  ("each setting asks again", "if was in (None, me.openai_by)", "if was is None"),
  ("a model of another kit is asked again", 'me.model.split("/")[0] in (', "me.model in ({me.model} | "),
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
  given(services=[{"name": "desk"}], quiet=5, fallback="opus"); w.step("set", "model", "groq/x", None, None, None); second = asked(); given(services=[{"name": "desk"}], quiet=5, fallback="haiku")
  if len(asked()) != 1 or asked() == second: return "another fallback does not reach a reply that waits for a limit"
  w.step("set", "model", "opus", None, None, None); third = asked(); given(services=[])
  if asked() != third: return "a model of another kit was asked again"

def signs(texts, Walk):
  """He signs in: the setting names his key beside all else that he set, the question of who could not go on goes away, and it asks again."""
  desk, his = {"name": "desk", "url": "http://desk"}, {"name": "openrouter", "url": "https://openrouter.ai/api/v1"}
  def out(own, why="no key of OpenRouter in {}. /openrouter_login signs you in"):
    w = Walk(texts, ["openai"]); w.given = lambda services: w.step("kit", "openai", texts["openai"], {"folder": "/k", "services": services})
    w.given(own); w.step("set", "model", "openrouter/a/b", None, None, None); w.step("ask", "ask99", "int", "work", [])
    w.all = lambda kind: [(n, one[2]) for n, one in w.open.items() if one[0] == kind]
    w.give(w.all("reply")[0][0], None, f"needs a person: {why}"); return w
  def says(own, *want, since=None, why="no key of OpenRouter in {}. /openrouter_login signs you in"):
    w = out(own, why); w.command("/openrouter_login")
    [(name, (run, stdin, *_))] = w.all("bash")
    if "/openai.py sign_in " not in run or json.loads(stdin) != {"services": own, "anew": False}: return f"it runs {run} on {stdin}"
    if since is not None: w.given(since)
    w.give(name, [0, "https://a\nhttps://b\n2026-12-24 01:20:33 ~/.config/furb/openrouter.key\nSigned in to OpenRouter\n", "", "a part of it still runs after its end"])
    [(one, (key, value, *_))] = w.all("config")
    if (key, value) != ("kits.openai.services", [*want]): return f"it sets {key} to {value}"
    w.given(value); w.give(one, "it was changed")
    if w.all("ask") or len(w.all("reply")) != 1: return f"once he is signed in there are open {w.open}"
    if "Signed in to OpenRouter." not in str(w.furb.inbox) + str(w.furb.history) + str(w.said): return "nobody says that he is signed in"
  new = {"key": {"file": "~/.config/furb/openrouter.key"}, "signed": "2026-12-24 01:20:33"}
  if bad := says([], {"name": "openrouter", **new}) or says([desk, his], desk, {**his, **new}) or says([], desk, {"name": "openrouter", **new}, since=[desk]): return bad
  if bad := says([{**his, **new, "signed": "before"}], {**his, **new}, why="OpenRouter refuses the key: no (401)"): return bad
  w = out([]); w.command("/openrouter_login"); [(first, _)] = w.all("bash"); w.command("/openrouter_login"); [(still, _)] = w.all("bash")
  if first != still or "a sign-in is waiting for its page already" not in str(w.said) + str(w.furb.inbox): return f"while a page waits he asks again, and {w.open} is open"
  for _ in range(3): w.command("/openrouter_login anew=yes")
  if [n for n, _ in w.all("bash")] != [first]: return f"three more presses left open {w.open}"
  w.command("/openrouter_login code=091128")
  if len(w.all("bash")) != 1 or "type them into its page" not in str(w.furb.inbox): return f"the digits of a mail gave {w.open}, and he reads {w.furb.inbox}"
  w.command("/openrouter_login code=wrong"); [_, (given, _)] = w.all("bash"); w.give(given, [0, "OpenRouter does not take the code: Invalid code (400)"])
  if [n for n, _ in w.all("bash")] != [first] or "The sign-in still waits" not in str(w.furb.inbox): return f"after a wrong code there are open {w.open}, and he reads {w.furb.inbox}"
  w.command("/openrouter_login code=http://localhost:1/x?code=y&z=1"); [_, (given, (_, stdin, *_))] = w.all("bash")
  if stdin != "http://localhost:1/x?code=y&z=1": return f"the code goes out as {stdin}"
  w.give(first, [1, "https://a\nhttps://b\nOpenRouter gave no key: access_denied"])
  if w.all("bash"): return f"once the sign-in ended there wait {w.open}"
  if w.all("config") or not w.all("ask") or "nobody is signed in to OpenRouter: OpenRouter gave no key: access_denied" not in str(w.furb.inbox): return f"after a refusal there are open {w.open}, and it read {w.furb.inbox}"
  w.command("/openrouter_login"); w.give(w.all("bash")[0][0], [0, "Your key is in the variable X. /openrouter_login anew=yes signs in for another one\n"])
  if w.all("config") or "Your key is in the variable X" not in str(w.said) + str(w.furb.inbox) or "OpenRouter: Your key" in str(w.said) + str(w.furb.inbox): return f"with a key that stands there are open {w.open}, and he reads {w.said}"
  w.command("/openrouter_login anew=yes"); [(last, (_, stdin, *_))] = w.all("bash"); w.give(last, [1, "x"])
  if not json.loads(stdin)["anew"]: return f"who wants another key gives {stdin}"
  w.command("/openrouter_login code=x")
  if w.all("bash") or "no sign-in is waiting" not in str(w.furb.inbox): return f"a code with no sign-in gives {w.open} and {w.furb.inbox}"

def adds(texts, Walk):
  """A provider that models.dev lists goes beside what he set, with its key in the place that he names and never in a message."""
  desk = {"name": "desk", "url": "http://desk"}
  w = Walk(texts, ["openai"]); w.step("kit", "openai", texts["openai"], {"folder": "/k", "services": [desk]})
  all_ = lambda kind: [(n, one[2]) for n, one in w.open.items() if one[0] == kind]
  said = lambda key, lacks="": json.dumps({"name": "zed", "url": "https://ai.zed.dev/v1", "key": key, "lacks": lacks, "models": ["a/b", "c"]})
  for line, place in ("/add_provider zed", {"env": "ZED_KEY"}), ("/add_provider zed key=~/zed.key", {"file": "~/zed.key"}), ("/add_provider zed key=MY_ZED", {"env": "MY_ZED"}):
    w.command(line); [(run, (words, *_))] = all_("bash")
    if not words.endswith("/openai.py provider zed" + line[17:].replace("key=", "").replace("~/zed.key", "'~/zed.key'")): return f"{line} runs {words}"
    w.give(run, [0, said(place)]); [(sets, (key, value, *_))] = all_("config")
    if (key, value) != ("kits.openai.services", [desk, {"name": "zed", "url": "https://ai.zed.dev/v1", "key": place}]): return f"{line} sets {key} to {value}"
    w.give(sets, "it was changed")
  if "zed answers at https://ai.zed.dev/v1 with the key in ZED_KEY. It has 2 models" not in str(w.said) + str(w.furb.inbox): return f"he reads {w.said}"
  w.command("/add_provider zed"); w.give(all_("bash")[0][0], [0, said({"env": "ZED_KEY"}, "no key of zed in the variable ZED_KEY")]); w.give(all_("config")[0][0], "it was changed")
  if "zed is added and cannot answer yet: no key of zed in the variable ZED_KEY." not in str(w.said) + str(w.furb.inbox): return f"with no key there he reads {w.said}"
  w.command("/add_provider zed key=zk-1234")
  if all_("bash") or "a key stands in no message" not in str(w.said) + str(w.furb.inbox): return f"a key in a message leaves open {w.open}"
  w.command("/add_provider zod"); w.give(all_("bash")[0][0], [1, "models.dev lists no provider zod. There are: zed"])
  if all_("config") or "models.dev lists no provider zod" not in str(w.said) + str(w.furb.inbox): return f"a name that nobody has leaves open {w.open}"
  for name in "openrouter", "anthropic":
    w.command(f"/add_provider {name}")
    if all_("bash") or f"furb has {name} already, so there is nothing to add: /login signs you in" not in str(w.said) + str(w.furb.inbox): return f"{name}, which furb has, leaves open {w.open}, and he reads {w.said}"
  w.command("/add_provider google"); w.give(all_("bash")[0][0], [0, json.dumps({"name": "gemini", "url": "https://g", "key": {"env": "GEMINI_API_KEY"}, "lacks": "", "models": []})])
  if [one["name"] for one in all_("config")[0][1][1]] != ["desk", "gemini"]: return f"a name that furb has another one for sets {all_('config')}"

SCENES = {"a provider by its name": adds, "a service that changed": changes, "a person signs in to OpenRouter": signs}
LINES = {"/add_provider zed key=~/a": {"name": "zed", "key": "~/a"}, "/openrouter_login anew=yes": {"anew": True}, "/openrouter_login code=y": {"code": "y"}}
WRITES = {"openai.py provider": '{"url": "https://ai.zed.dev/v1", "key": {"env": "ZED_KEY"}, "lacks": "", "models": ["a/b"]}'}
WORDS = {("add_provider", "key"): ("~/zed.key", "~/zed.key")}
BEGUN = "me.router = lasts.id"  # a sign-in that waits for its code

def tried():
  """The stand-ins of try.py."""
  import importlib.util
  from kills import ROOT
  spec = importlib.util.spec_from_file_location("openai_try", ROOT / "kits/openai/try.py"); spec.loader.exec_module(its := importlib.util.module_from_spec(spec))
  return its

def own_model(w):
  """A model of an Ollama on his machine stands in the list with nothing set, answers beside the others, and goes on by itself after its server was off."""
  its = tried(); at = its.serve("Ollama", ("qwen",), program="say('I run on your machine')")
  w.until("to main +script"); w.kill()
  toml = w.base / "home/furb.toml"; toml.write_text(f"kits.openai.local = [{at.server_port}]  # in place of the usual ports, where a true one can stand\n" + toml.read_text())
  w.daemon(); w.open(); w.until("to main +script.* effort"); w.type("\x1bOQ"); w.until("Change the model"); w.type("local/"); w.until("local/qwen +default +"); w.until("Ollama on this machine"); w.shown("found"); w.type("\r"); w.until("to main +local/qwen")
  w.type("who are you?\r"); w.until("\n +I run on your machine"); w.shown("answers")
  port = its.off(at); w.type("and now?\r"); w.until("the server of local/qwen cannot be reached"); w.shown("off")
  its.serve("Ollama", ("qwen",), port=port, program="say('I am here again')"); w.until("\n +I am here again")

def signs_in(w):
  """He signs in to OpenRouter from the window: he refuses first and reads why, then he allows it, and what he said is answered with nothing more to press."""
  import stat
  from kills import ROOT
  its = tried(); its.begin()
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
  w.open(); w.until("openrouter/maker/one answers once you are signed in to OpenRouter"); w.type("are you there?\r"); w.until("are you there")
  its.served["page"] = "refuses"; w.type("/model openrouter"); w.until("not ready +enter to run /openrouter_login"); w.shown("mends"); w.type("\r"); w.until("OpenRouter +signing in"); w.until("Allow a key for furb"); w.shown("signing")
  w.press(*w.find("Open the page again")); opened(1)
  assert not its.codes and "signing in" in w.text(), "another browser than that of this scenario took the page"
  (tools / "may").touch(); w.until("Sign-in did not finish: the page gave no key, since it was not allowed there"); w.shown("failed")
  assert (tools / "opened").read_text().startswith(its.served["url"][:-3] + "/auth?callback_url="), "the page did not open again"
  its.served["page"] = "allows"; w.type("\r"); w.until("Allow a key for furb")
  w.press(*w.find("Sign in on another device")); w.until("Enter the code of 36 signs"); opened(2)
  w.type("091128\r"); w.until("OpenRouter sends these digits by mail"); w.until("OpenRouter +signing in"); w.shown("digits")
  w.type("\r"); w.until("Enter the code of 36 signs"); w.type("wrong\r"); w.until(r"The sign-in still\s+waits"); w.shown("wrong")
  code = its.browse((tools / "opened").read_text().split()[-1]); w.type("\r"); w.until("Enter the code of 36 signs"); w.type(code + "\r")
  w.until("OpenRouter +signed in"); w.until("(?s)Your key is in .*openrouter.key,\\s+since\\s+20"); w.shown("signed"); assert " failed: " not in w.text(), w.text(); w.type("\x1b"); w.until("I am back")
  path = w.base / "home/openrouter.key"
  assert path.read_text() == its.KEY and stat.S_IMODE(path.stat().st_mode) == 0o600, "the key is not his alone"
  assert its.asked[-1][2] == "Bearer " + its.KEY, "the model was asked with another key"
  kept = [p for p in w.base.rglob("*") if p.is_file() and p != path and p.stat().st_size < 1 << 26 and its.KEY.encode() in p.read_bytes()]
  assert not kept, f"the key stands in {kept}"
  assert 'name = "openrouter"' in toml.read_text() and "signed = " in toml.read_text(), toml.read_text()
  w.type("/login\r"); w.until("Search providers"); w.type("openrouter"); w.until("enter choose a model"); w.type("\r"); w.until("Change the model +openrouter"); w.until("maker/one"); w.shown("router_models")
  assert "opus" not in w.text() and "local/" not in w.text(), w.text(); w.type("\x1b"); w.until("enter choose a model"); w.type("\x1b"); w.until("(?s)^(?!.*choose a model)")
  w.type("/openrouter_login anew=no\r"); w.until("OpenRouter +signed in"); w.rest(1); assert "signed in" in w.text(), f"a page opened that he did not want:\n{w.text()}"
  w.type("\x1b"); w.until("I am back"); w.type("/openrouter_login anew=yes\r"); w.until("OpenRouter +signing in"); w.until("Allow a key for furb")

def signs_picked(w):
  """Who picks a model that has no key from the list of f2 comes to its sign-in, and to no model of that name."""
  w.until("to main +script"); w.kill()
  toml, tools = w.base / "home/furb.toml", w.base / "tools"
  toml.write_text(toml.read_text() + '\n[[kits.openai.services]]\nname = "openrouter"\nurl = "http://127.0.0.1:9/api/v1"\n')
  tools.mkdir()
  for one in "open", "xdg-open": (tools / one).write_text("#!/bin/sh\n"); (tools / one).chmod(0o700)
  w.env = {**w.env, "PATH": f"{tools}:{os.environ['PATH']}", "BROWSER": f"{tools}/open %s", "OPENROUTER_API_KEY": ""}
  w.daemon(); w.open(); w.until("to main +script"); w.type("\x1bOQ"); w.until("Change the model|/model"); w.type("openrouter"); w.until("openrouter_login"); w.shown("listed")
  w.type("\r"); w.until("OpenRouter +signing in"); w.shown("signing"); assert "/model /" not in w.text(), w.text()

def signs_early(w):
  """He asks for the page before the session said which models he has: with a key that stands none opens, and the view says where it is. With none it opens at once, and once though he asked twice."""
  w.until("to main +script"); w.kill()
  toml, tools, slow = w.base / "home/furb.toml", w.base / "tools", w.base / "home/kits/slow"
  tools.mkdir(); slow.mkdir(parents=True); (tools / "mine").write_text("a key")
  toml.write_text(toml.read_text() + f'\n[[kits.openai.services]]\nname = "openrouter"\nurl = "http://127.0.0.1:9/api/v1"\nkey = {{ file = "{tools}/mine" }}\n')
  (slow / "kit.toml").write_text('about = "says who answers once the scenario is over"\ndefault = true\n[provider]\nmodels = ["slow"]\nprogram = "slow.sh"\nwho = true\n')
  (slow / "slow.sh").write_text(f"#!/bin/sh\nwhile test -d {tools}; do sleep 0.1; done\necho '{{}}'\n")
  (tools / "browser").write_text(f'#!/bin/sh\necho "$1" >> {tools}/opened\n')
  for one in slow / "slow.sh", tools / "browser": one.chmod(0o700)
  w.env = {**w.env, "BROWSER": f"{tools}/browser %s", "OPENROUTER_API_KEY": ""}
  w.daemon(); w.open(); w.until("to main +script")
  w.type("/openrouter_login\r"); w.until("(?s)OpenRouter +ready.*Your key is in .*mine"); w.shown("early"); assert not (tools / "opened").exists(), "a page opened though his key stands"
  w.type("\x1b"); w.until("to main +script"); (tools / "mine").unlink()
  w.type("/openrouter_login\r"); w.until("OpenRouter +(ready|signing)"); w.type("\x1b"); w.until("to main +script"); w.type("/openrouter_login\r"); w.until("Allow a key for furb"); end = time.monotonic() + 60
  while not (tools / "opened").exists(): assert time.monotonic() < end, f"no page opened:\n{w.text()}"; w.rest(0.1)
  w.rest(1); w.shown("opens")  # a second page would come right behind it
  assert len((tools / "opened").read_text().split()) == 1, f"for one sign-in these pages opened: {(tools / 'opened').read_text()}"

def signs_busy(w):
  """The session takes its time to begin a sign-in: the view says so with the press, and what he presses meanwhile opens no second page."""
  w.until("to main +script"); w.kill()
  toml, tools = w.base / "home/furb.toml", w.base / "tools"
  tools.mkdir(); (tools / "browser").write_text(f'#!/bin/sh\necho "$1" >> {tools}/opened\n'); (tools / "browser").chmod(0o700)
  toml.write_text(toml.read_text() + '\n[[kits.openai.services]]\nname = "openrouter"\nurl = "http://127.0.0.1:9/api/v1"\n')
  w.env = {**w.env, "BROWSER": f"{tools}/browser %s", "OPENROUTER_API_KEY": ""}
  w.daemon(); w.open(); w.until("to main +script")
  def pages(many):
    end = time.monotonic() + 60
    while not (tools / "opened").exists() or len((tools / "opened").read_text().split()) < many: assert time.monotonic() < end, f"no page opened:\n{w.text()}"; w.rest(0.1)
  w.type("/openrouter_login\r"); w.until("Allow a key for furb"); pages(1); w.press(*w.find("Stop")); w.until("Sign-in did not finish")
  busy = lambda sign: subprocess.run(["pkill", sign, "-f", f"serve {w.room}"], check=True)
  busy("-STOP")
  try: w.type("\r"); w.until("furb begins the sign-in", 5); w.shown("busy"); w.type("\r"); w.rest(3.5); w.type("\r"); w.rest(0.5)
  finally: busy("-CONT")
  w.until("Allow a key for furb"); pages(2); w.rest(1.5)
  assert len((tools / "opened").read_text().split()) == 2, f"for two sign-ins these pages opened: {(tools / 'opened').read_text()}"

def adds_by_name(w):
  """As he types /add_provider, what can be added stands there: a row says that the list is read, then why it cannot be, and then its names, the one whose key he has first and none that is on."""
  import socket
  w.until("to main +script"); w.kill()
  toml = w.base / "home/furb.toml"; toml.write_text(toml.read_text() + '\n[[kits.openai.services]]\nname = "ison"\nurl = "https://ison.example/v1"\n')
  held = socket.create_server(("127.0.0.1", 0)); at = f"http://127.0.0.1:{held.getsockname()[1]}"  # it takes a call and says nothing, as a network that is slow
  w.env = {**w.env, "XDG_STATE_HOME": str(w.base / "state"), "https_proxy": at, "HTTPS_PROXY": at, "YOURS_KEY": "a key"}
  w.daemon(); w.open(); w.until("to main +script")
  w.type("/add_provider "); w.until("Reading the list of providers"); w.shown("reads"); held.close()
  w.until("The list of models.dev cannot be read now"); w.shown("none")
  one = lambda name, **more: {"url": f"https://{name}.example/v1", "env": [f"{name.upper()}_KEY"], "form": True, "models": {}, **more}
  path = w.base / "state/furb/openai/dev/providers.json"; path.parent.mkdir(parents=True, exist_ok=True)
  path.write_text(json.dumps({"apart": one("apart"), "ison": one("ison"), "other": one("other", form=False), "placed": one("placed", url="https://${NAME}.example/v1"), "yours": one("yours")}))
  w.rest(10.5); w.type("a"); w.until("apart +its key goes into APART_KEY"); w.type("\x7f"); w.until("(?s)yours +your key is in YOURS_KEY.*apart +its key goes into APART_KEY"); w.shown("names")
  assert not any(name in w.text() for name in ("ison ", "other ", "placed ")), f"what is on or cannot be added is offered:\n{w.text()}"
  w.type("\t"); w.until("/add_provider yours")

WINDOWS = {"adds_by_name": ('say("heard")', adds_by_name, {".keep": ""}), "own_model": ('say("heard")', own_model, {".keep": ""}), "router_in": ('say("heard")', signs_in, {".keep": ""}), "router_picked": ('say("heard")', signs_picked, {".keep": ""}), "router_early": ('say("heard")', signs_early, {".keep": ""}), "router_busy": ('say("heard")', signs_busy, {".keep": ""})}
WINDOW_PLANTS = {"adds_by_name": ("if name not in own]", "]"), "own_model": ("if name == '*' else {}} if mine else", "if name == 'none' else {}} if mine else", "openai.py"),
  "router_early": ('not asked() and (anew or stands()', 'known() and (anew or stands()'),
  "router_busy": ('return me.now - signing.sent < 20 and', 'return me.now - signing.sent < 0 and'),
  "router_in": ('(a := signs()): own.no = ""; send(command=f"/openrouter_login code=', '(a := signs()): own.no = ""; print(f"/openrouter_login code=')}
