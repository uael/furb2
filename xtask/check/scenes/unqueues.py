WORDS = """x = 1
#held
say("first ended")
---
y = 2
#held
say("second ended")
---
said = [t for w, t in history if w[0] == "@"]
say(f"read {len(said)}: {said[-1].split(chr(10))[0].upper()}")"""
PLANT = '@wrap("says")\ndef _(below, said): return {**said, "command": "/unsay 99999"} if str(said.get("command"))[:7] == "/unsay " else below\n'

def unqueues(w):
  """The up arrow in an empty input, or a press on its mark, takes a queued message out of the queue: it stands in the input alone, and its agent reads only what he sends then."""
  import re
  kit = w.base / "home/kits/script"; script, go = kit / "script.py", kit / "go"
  said = script.read_text(); at = 'if text.startswith("# slowly'; assert said.count(at) == 1, "the script writes its words at another place"
  script.write_text(said.replace(at, """if "#held" in text:
  first, text = text.split("#held")
  print(json.dumps({"text": first}), flush=True)
  while not os.path.exists(os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), "go")): time.sleep(0.05)
""" + at))
  queued = "queued ✕ +\\d\\d:\\d\\d"
  def fixes():
    w.type("paint the dor\r"); w.until(queued); w.rest(1.2)
    w.type("x"); w.press(*w.find("queued ✕")); w.until("send or save what you write first"); w.shown("queue_mark"); w.type("\x7f"); w.rest(0.3)
    w.press(*w.find("queued ✕")); w.until(r"(?s)\A(?!.*queued)"); w.rest(1)
    assert w.text().count("paint the dor") == 1 and "/unsay" not in w.text() and "too late" not in w.text(), w.text()
    w.type("\x7for\r"); w.until(queued)
  w.resize(66, 50); w.until("to main +script"); w.type("begin\r"); w.until("x = 1"); w.type("go on\r"); w.until("y = 2"); w.rest(1.2)
  fixes(); w.shown("unqueued"); go.write_text(""); w.until("read 3: PAINT THE DOOR"); assert not re.search(r"paint the dor\s", w.text()), w.text()
