"""chains: minds beside yours. Ask a fresh one for a judgment that your own past would bend: prompt(bool, question, await chain("judge"))."""

def chain(label, source="", model=""):
  """A mind with a module of its own, which works while you do: await prompt(str, brief, await chain("reader")). A fresh one knows only what you tell it, and craft shows it how to begin.
  source=me.name copies you as you stand, each name and each turn, for the price of a cached read. What runs goes on in you alone."""
  return act("mind", label, source, model or me.model)
