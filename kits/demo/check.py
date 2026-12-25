"""With no account one press plays a real piece of work, and each step stands in plain words."""
import subprocess

def demo(w):
  """The first page offers the demo while no model can answer. A press opens a session in which one kept run plays again: each step is told, the agents, the files and the tests are real, a word of his gets an answer, and the end names the way to a model of his own and back."""
  w.resize(100, 40); w.until("to main +script"); w.kill()
  toml = w.base / "home/furb.toml"
  toml.write_text(toml.read_text().replace('"script"', '"openrouter/maker/one"')); w.env = {**w.env, "OPENROUTER_API_KEY": ""}
  w.daemon(); w.open(); w.until("openrouter/maker/one is not ready"); w.until("/demo  click to watch a real piece of work"); w.rest(1); w.shown("demo_offer")
  w.press(*w.find("/demo  click")); w.until("Demo  The words of the model are kept|The demo stands", 90)
  if "The demo stands" in w.text(): w.press(*w.find("The demo stands"))
  w.until("Demo  The words of the model are kept", 60); w.shown("demo_begins")
  w.until(r"Play the tests +2 of 5", 60); w.shown("demo_tests")
  w.until(r"Repair the files, all at the same time +4 of 5", 60); w.rest(4)
  for wide, high in (60, 55), (150, 40), (198, 66): w.resize(wide, high); w.until("Demo  The words"); w.rest(0.5); w.shown(f"demo_{wide}x{high}")
  w.resize(100, 40)
  w.until("That was a real piece of work", 120); w.until("All 6 tests pass"); w.rest(1); w.shown("demo_over")
  assert "/login  sign in to a model of your own" in w.text(), w.text()
  shop = next((w.base / "home/state/demo").glob("*/shop"))
  assert subprocess.run(["python3", "-m", "unittest"], cwd=shop, stdin=subprocess.DEVNULL, capture_output=True).returncode == 0, "the tests of the project fail"
  w.type("are you there?\r"); w.until("nobody reads what you write here", 60); w.rest(1); w.shown("demo_answers")
  w.press(*w.find("/login  sign in")); w.until("Search providers"); w.shown("demo_login"); w.type("\x1b"); w.until("That was a real piece of work")
  w.press(*w.find("back  to your session")); w.until("openrouter/maker/one is not ready", 60)

def demo_stop(w):
  """/demo works from any session, and a press stops it for good: the kept words never tell of work that was cut."""
  w.resize(60, 24); w.until("What shall we do in"); w.type("/demo\r")
  w.until("[1-5] of 5|The demo stands", 90)
  if "The demo stands" in w.text(): w.press(*w.find("The demo stands"))
  w.until("[1-5] of 5", 60); w.shown("demo_low")
  w.until("4 of 5", 90); w.rest(2); w.press(*w.find("■  stop")); w.until("The demo stopped here", 60); w.rest(1); w.shown("demo_stopped")
  w.type("/resume\r"); w.until("This replay was stopped and does not go on", 60); w.until("The demo stopped here", 60)
  w.rest(8); assert "All 6 tests pass" not in w.text() and "4 of 5" not in w.text(), f"it tells what did not happen:\n{w.text()}"
  w.press(*w.find("back  to your session")); w.until("What shall we do in", 60)

WINDOWS = {"demo": ('say("ok")', demo), "demo_stop": ('say("ok")', demo_stop)}
WINDOW_PLANTS = {"demo": ('one["ready"] or me.far', 'True'), "demo_stop": ('order(f"/stop agent={me.first}")', 'pass')}
