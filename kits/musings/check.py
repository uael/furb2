"""The checks of the kit musings, in the real window."""
STAND_IN = """if not os.path.exists(os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), "go")):
  for n, one in enumerate(["**Weigh** the two doors first. ", "Then look at the hall. ", "The red one is nearer to it."], 1): print(json.dumps({"thinks": one, "thought": 400 * n}), flush=True); time.sleep(0.1)
  while not os.path.exists(os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), "go")): time.sleep(0.1)
"""

def thinks(w):
  """While a model thinks, one row tells its tokens and its last words, a click opens all of it, and the program that came of it keeps it once he opens that."""
  script = w.base / "home/kits/script/script.py"; said, at = script.read_text(), "text = words["
  assert said.count(at) == 1, "the script takes its words at another place"
  script.write_text(said.replace(at, STAND_IN + at))
  w.resize(90, 40); w.until("to main +script"); w.type("begin\r")
  w.until("Thinking +1,200 tokens +.*nearer to it"); assert "Weigh the two" not in w.text(), w.text()
  w.press(*w.find("1,200 tokens")); w.until("(?m)^ +Weigh the two doors first"); assert "**" not in w.text(), w.text()
  w.press(*w.find("1,200 tokens")); w.until(r"(?s)\A(?!.*Weigh the two)")
  w.rest(1); (script.parent / "go").touch()
  w.until("(?m)^ +All is said"); w.rest(1); assert "Thought" not in w.text(), "a folded program is one row:\n" + w.text()
  w.press(*w.find("▸ Ran")); w.until("Thought +\\d+s +Weigh the two doors first"); w.press(*w.find("Thought +\\d+s")); w.until("(?m)^ +Weigh the two doors first.*\\n?.*nearer to it")

WINDOWS = {"thinks": ('await bash("echo one; echo two")\nsay("All is said.")', thinks)}
WINDOW_PLANTS = {"thinks": ("if not flow or not (flow.thinks or flow.thought): return below", "if flow is not None: return below")}
