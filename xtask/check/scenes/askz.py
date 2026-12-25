"""askz: probe"""
WORDS = """one = await ask(bool, "Shall I?", to="@people")
await bash("sleep 2")
two = await ask(typing.Literal["red", "blue"], "Which one?", to="@people")
await bash("sleep 77")"""
PLANT = "notices.clear()"
def askz(w):
  """Probe."""
  got = []
  def look(what): got.append(what + "\n" + "\n".join(r for r in w.text().split("\n")[-12:] if r.strip(" ┃")))
  w.until("to main +script"); w.type("Go\r"); w.until("enter answer")
  w.type("x"); w.until("┃ x"); w.until("tab to choose"); w.type("\x15"); w.until("enter answer"); look("cleared"); w.type("1\r")
  w.until("sleep 2"); w.type("a draft"); w.rest(0.1); look("at once"); w.rest(0.5); look("typed"); w.until("tab to choose[^›]*Which one"); look("asked")
  assert False, "\n=======\n".join(got)
