import re
WORDS = 'say("It is said.")'
PLANT = '@click("idle")\ndef _(what): pass\n'

def idles(w):
  """The side of a wide window stands on the ground of the page. It names main and the last four of the others: the rest share one row, and a press shows each of them."""
  w.resize(140, 44); w.until("to main +script")
  for name in ("ash", "birch", "cedar", "doug", "elm", "fir", "gorse"): w.type(f"/start_agent {name}\r"); w.until(f"(?m) {name} +idle")
  w.until("3 more idle"); w.rest(0.5); w.until("3 more idle")
  assert sum(bool(re.search(f" {name} +idle", w.text())) for name in ("ash", "birch", "cedar", "doug", "elm", "fir", "gorse")) == 4, w.text()  # which four depends on who did something last
  y = w.find("Agents +")[1]
  assert w.fills(y)[-2] == w.fills(y)[1], "the side has a ground of its own"
  for _ in range(3):  # a kit can still run something for the last agent, and then the rows move under the press
    w.press(*w.find("\\d more idle")); w.rest(1.5)
    if "show fewer" in w.text(): break
  w.until("show fewer"); w.until("(?m) ash +idle"); w.resize(140, 15); w.until("show fewer +↓ \\d more"); w.rest(0.5)  # the way back stands also where the list is longer than its room
  w.press(*w.find("show fewer")); w.until("\\d more idle")
