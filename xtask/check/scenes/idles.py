import re
WORDS = 'say("It is said.")'
PLANT = '@click("idle")\ndef _(what): pass\n'

def idles(w):
  """The side of a wide window stands on the ground of the page. With many agents it names main, and those that neither work nor need him share one row, where a press shows each of them."""
  w.resize(140, 44); w.until("to main +script")
  for name in ("ash", "birch", "cedar", "doug", "elm", "fir", "gorse"): w.type(f"/start_agent {name}\r"); w.until(f"(?m) {name} +idle")
  w.until("7 more idle"); w.rest(0.5)
  assert not re.search(" (ash|birch|cedar|doug|elm|fir|gorse) +idle", w.text()), w.text()
  y = w.find("Agents +")[1]
  assert w.fills(y)[-2] == w.fills(y)[1], "the side has a ground of its own"
  for _ in range(3):  # a kit can still run something for the last agent, and then the rows move under the press
    w.press(*w.find("\\d more idle")); w.rest(1.5)
    if "show fewer" in w.text(): break
  w.until("show fewer"); w.until("(?m) ash +idle"); w.rest(0.5)
  def cut(high): w.resize(140, high); w.rest(1); return re.search(r"show fewer +↓ \d more", w.text())  # how many rows the side has beside the list differs by machine
  assert any(cut(high) for high in range(17, 9, -1)), "the way back stands not where the list is longer than its room:\n" + w.text()
  w.press(*w.find("show fewer")); w.until("\\d more idle")
