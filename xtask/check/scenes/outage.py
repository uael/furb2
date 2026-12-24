WORDS = """said = [t for w, t in history if w[0] == "@"]
if said and said[-1][:4] == "make":
  for name in ("ann", "ben"): await talk(name, begin={"model": me.model, "given": {"by": me.name}, "source": "", "row": 0})
  say("They are here")
else: say(f"{me.name} answers again")"""
PLANT = '@wrap("requests")\ndef _(below): return None\n'

def outage(w):
  """Three agents that wait for one provider say it once: how many, when the next try comes, one press for another model, and why. All of it goes once the provider answers."""
  import time
  kit = w.base / "home/kits/script"; script, down = kit / "script.py", kit / "down"
  said = script.read_text(); at = "text = words["; assert said.count(at) == 1, "the script takes its words at another place"
  script.write_text(said.replace(at, """down = os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), "down")
while os.path.exists(down):
  since, until = map(float, open(down).read().split())
  print(json.dumps({"waits": "The script has given no answer since 10:16 (529 overloaded). Nothing is lost, and it goes on by itself", "down": since, "until": until, "tries": 2}), flush=True); time.sleep(1)
print(json.dumps({"waits": ""}), flush=True)
""" + at))
  w.resize(66, 55); w.until("Describe a task, or ask anything"); w.type("make\r"); w.until("(?m)^ +They are here"); w.rest(0.5)
  down.write_text(f"{time.time()} {time.time() + 300}")
  w.type("hello main\r"); w.until(r"main waits +next try in 4m \d\ds +change the model")
  w.type("@ann hello ann\r"); w.type("@ben hello ben\r"); w.until(r"3 agents wait +next try in 4m \d\ds +change the model"); w.rest(0.5)
  w.shown("outage"); assert w.text().count("no answer since 10:16 (529 overloaded") == 1 and "Nothing is lost" not in w.text(), "one cause stands more than once:\n" + w.text()
  down.unlink(); w.until("main answers again"); w.until(r"(?s)\A(?!.*next try in)(?!.*overloaded)")
