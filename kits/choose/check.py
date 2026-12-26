"""The laws of choose. From the folder of furb: PYTHONPATH=check uv run -q --no-project -p 3.14 python -B kits/choose/check.py"""
from kit import prove

CLOSE = """v = await choose("Which color?", {"blue": [80, "calm"], "red": [90, "bold"]})\nprint("so", v)"""
CLEAR = CLOSE.replace("80", "20")

def clear(w):
  """A best answer that leads clearly is taken, and nobody waits"""
  assert "so red" in w.go(CLEAR)

def close(w):
  """A close choice waits for a person, the heaviest first, and takes his own words"""
  assert "so red" not in w.go(CLOSE)
  assert w.asked[-1][3]["options"][0]["value"] == "red"
  assert "so green" in w.go('="green"')

def his(w):
  """What nobody can undo is asked, however clear it is"""
  w.go(CLEAR.replace("})", "}, his='It is gone for good')"))
  assert w.asked and "so blue" in w.go('="blue"')

def back(w):
  """A question in place of an answer chooses nothing"""
  w.go(CLOSE)
  assert "he asks back: Why red?" in w.go('="Why red?"')

def away(w):
  """While he is away the best is taken, he reads it when he writes again, and is asked again then"""
  w.go("@Hello")
  assert "#away\nPaint it" in w.go("# @ada\naway('Paint it')")  # what an agent writes never stands in the name of a person
  w.go("/away('Paint it')")
  assert "so red" in w.go(CLOSE) and "asked nothing now" in w.go("await ask(str, 'Which size?', '@people')")
  w.go("forget()")
  w.go("@I am back")
  assert "Which color? **red**" in w.said[-1]
  w.go(CLOSE)
  assert w.asked

prove("kits/choose", {clear: ('top - rest[0] >= settings["lead"]', "False"), close: ("not (many or his) and", "True or"), his: ("not (many or his)", "not many"), back: ('in ("?", ', 'in ("!", '), away: ("me.away, took = \"\", me.took", "took = []")})
