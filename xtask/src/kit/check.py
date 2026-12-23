"""What an agent that calls NAME() gets."""
PROGRAMS = ["print(NAME('a'))"]  # the random walks play each one among all others
PLANTS = [("NAME loses its text", " of {text}", "")]  # a fault, what stands in agent.py and what comes in its place: a scene must see it

def gives(texts, Walk):
  """An agent reads what NAME() gave. A scene returns nothing when all is right, and else what is wrong."""
  w = Walk(texts, ["NAME"]); w.step("ask", "ask9", "int", "work", [])
  w.give(next(name for name, call in w.open.items() if call[0] == "reply"), ["print('GOT', NAME('a'))", 100])
  read = [text for _, text in w.furb.history + w.furb.inbox if "GOT NAME" in text]
  if len(read) != 1 or "GOT NAME of a" not in read[0]: return f"the agent reads {read}"

SCENES = {"an agent calls NAME": gives}
