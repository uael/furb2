WORDS = """if "looked" not in globals(): looked, said_ = 1, await bash("echo hello")
else: say("It is done")"""
PLANT = '@on("drawn")\ndef _(agent): notice("the page failed", "bad", 30) if any(i.sort == "program" and i.call.end is not None and not i.call.value for i in items) else None'

def stops_early(w):
  """He stops an agent before it wrote its first line. The page goes on with what comes after, and no fault stands above the input."""
  script = w.base / "home/kits/script/script.py"; slow = script.parent / "slow"
  said = script.read_text(); at = "text = words["; assert said.count(at) == 1, "the script takes its words at another place"
  script.write_text(said.replace(at, """if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), "slow")): time.sleep(60)
""" + at)); slow.touch()
  w.resize(100, 34); w.until("to main +script"); w.type("go\r"); w.until("Thinking"); w.rest(1.5); w.type("\x1b"); w.rest(0.2); w.type("\x1b"); w.until("topped"); w.rest(1)
  slow.unlink(); w.type("go on\r"); w.until("Ran echo hello"); w.rest(0.5)
  assert "failed" not in w.text(), w.text()
